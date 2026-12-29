"""Bazani Telegram'dagi yopiq kanalda saqlash.

Bepul hostinglarda (Render) disk vaqtinchalik: qayta ishga tushganda fayllar
o'chadi. Shuning uchun:
  * bot ishga tushganda kanaldagi mahkamlangan xabardan bazani yuklab oladi;
  * har daqiqada, baza o'zgargan bo'lsa, o'sha xabardagi faylni yangisiga almashtiradi
    (kanal to'lib ketmaydi — xabar bitta);
  * kuniga bir marta alohida nusxa qoldiradi (tarix uchun);
  * to'xtash oldidan oxirgi marta saqlaydi.
"""
import asyncio
import gzip
import logging
import os
import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import BufferedInputFile, InputMediaDocument

from .db import DB

log = logging.getLogger(__name__)
FILENAME = "vocab_bot.db.gz"


def _valid_sqlite(path: Path) -> bool:
    try:
        c = sqlite3.connect(str(path))
        ok = c.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        has_users = c.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'").fetchone()
        c.close()
        return ok and bool(has_users)
    except sqlite3.Error:
        return False


async def restore(bot: Bot, chat_id: int, db_path: str) -> bool:
    """Kanaldagi mahkamlangan nusxani db_path ga yozadi. Nusxa bo'lmasa False."""
    chat = await bot.get_chat(chat_id)
    msg = chat.pinned_message
    if not msg or not msg.document or msg.document.file_name != FILENAME:
        log.info("Kanalda zaxira nusxa yo'q — yangi baza bilan boshlanadi")
        return False
    with tempfile.TemporaryDirectory() as tmp:
        gz = Path(tmp) / FILENAME
        raw = Path(tmp) / "bot.db"
        await bot.download(msg.document, destination=gz)
        with gzip.open(gz, "rb") as src, open(raw, "wb") as dst:
            shutil.copyfileobj(src, dst)
        if not _valid_sqlite(raw):
            log.error("Kanaldagi nusxa buzilgan — ishlatilmadi")
            return False
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        for suffix in ("", "-wal", "-shm"):
            Path(db_path + suffix).unlink(missing_ok=True)
        shutil.move(str(raw), db_path)
    log.info("Baza kanaldan tiklandi (%s)", msg.date)
    return True


class TelegramBackup:
    def __init__(self, bot: Bot, db: DB, chat_id: int):
        self.bot, self.db, self.chat_id = bot, db, chat_id
        self.message_id: int | None = None
        self.saved_changes = -1
        self.archive_day: str | None = None
        self.lock = asyncio.Lock()

    def _snapshot(self) -> bytes:
        """Ishlayotgan bazadan izchil nusxa (sqlite backup API) va gzip."""
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "snap.db")
            dst = sqlite3.connect(p)
            self.db.conn.backup(dst)
            dst.close()
            with open(p, "rb") as f:
                return gzip.compress(f.read(), compresslevel=6)

    async def init(self) -> None:
        chat = await self.bot.get_chat(self.chat_id)
        msg = chat.pinned_message
        if msg and msg.document and msg.document.file_name == FILENAME:
            self.message_id = msg.message_id
        self.saved_changes = self.db.conn.total_changes
        # tez-tez qayta ishga tushganda kunlik nusxalar ko'payib ketmasin
        self.archive_day = datetime.now(timezone.utc).date().isoformat()

    async def save(self, force: bool = False) -> bool:
        async with self.lock:
            changes = self.db.conn.total_changes
            today = datetime.now(timezone.utc).date().isoformat()
            if not force and changes == self.saved_changes and self.archive_day == today:
                return False
            data = self._snapshot()
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            caption = (f"💾 Bot bazasi (zaxira) · {stamp}\n"
                       "Natijalaringiz shu faylda saqlanadi — xabarni o'chirmang va mahkamdan olmang.")
            doc = BufferedInputFile(data, filename=FILENAME)
            if self.message_id:
                try:
                    await self.bot.edit_message_media(
                        chat_id=self.chat_id, message_id=self.message_id,
                        media=InputMediaDocument(media=doc, caption=caption))
                except TelegramBadRequest as e:
                    if "not modified" not in str(e).lower():
                        log.warning("Zaxira xabarini yangilab bo'lmadi (%s) — yangisi yuboriladi", e)
                        self.message_id = None
            if not self.message_id:
                msg = await self.bot.send_document(self.chat_id, doc, caption=caption,
                                                   disable_notification=True)
                self.message_id = msg.message_id
                await self.bot.pin_chat_message(self.chat_id, msg.message_id,
                                                disable_notification=True)
            if self.archive_day != today and self.chat_id < 0:  # arxiv faqat kanal/guruhda
                # kunlik tarix nusxasi (mahkamlanmaydi)
                await self.bot.send_document(
                    self.chat_id, BufferedInputFile(data, filename=f"archive-{today}.db.gz"),
                    caption=f"🗂 Kunlik nusxa · {today}", disable_notification=True)
                self.archive_day = today
            self.saved_changes = changes
            log.info("Baza kanalga saqlandi (%d KB)", len(data) // 1024)
            return True

    async def save_quietly(self) -> None:
        try:
            await self.save()
        except Exception:
            log.exception("Zaxira saqlashda xato — keyingi daqiqada qayta uriniladi")
