import asyncio
import gzip
from types import SimpleNamespace

from aiogram.types import BufferedInputFile

from app import backup
from app.db import DB


class FakeBot:
    """Kanalni taqlid qiladi: xabarlar, mahkamlash, faylni almashtirish."""

    def __init__(self):
        self.msgs, self.pinned, self.next_id = {}, None, 1

    async def get_chat(self, chat_id):
        m = self.msgs.get(self.pinned)
        pinned = None
        if m:
            pinned = SimpleNamespace(message_id=self.pinned, date="now",
                                     document=SimpleNamespace(file_name=m["name"], data=m["data"]))
        return SimpleNamespace(pinned_message=pinned)

    async def send_document(self, chat_id, doc: BufferedInputFile, caption=None, **kw):
        mid = self.next_id
        self.next_id += 1
        self.msgs[mid] = {"name": doc.filename, "data": doc.data}
        return SimpleNamespace(message_id=mid)

    async def pin_chat_message(self, chat_id, message_id, **kw):
        self.pinned = message_id

    async def edit_message_media(self, chat_id, message_id, media):
        self.msgs[message_id] = {"name": media.media.filename, "data": media.media.data}

    async def download(self, document, destination):
        with open(destination, "wb") as f:
            f.write(document.data)


def test_save_and_restore_roundtrip(tmp_path):
    async def go():
        bot = FakeBot()
        db = DB(str(tmp_path / "a.db"))
        db.ensure_user(42)
        db.update_user(42, level="B1", onboarded=1, streak=7)
        store = backup.TelegramBackup(bot, db, -100)
        await store.init()
        assert await store.save(force=True)
        assert bot.pinned == 1 and len(bot.msgs) == 1          # bitta mahkamlangan xabar
        assert not await store.save()                          # o'zgarish yo'q — yuborilmaydi
        db.update_user(42, streak=8)
        assert await store.save()
        assert len(bot.msgs) == 1                              # o'sha xabar yangilandi, yangisi emas
        assert gzip.decompress(bot.msgs[1]["data"])[:15] == b"SQLite format 3"

        target = str(tmp_path / "restored" / "b.db")
        assert await backup.restore(bot, -100, target)
        r = DB(target)
        u = r.get_user(42)
        assert u["level"] == "B1" and u["streak"] == 8
    asyncio.run(go())


def test_restore_ignores_missing_or_broken(tmp_path):
    async def go():
        bot = FakeBot()
        assert not await backup.restore(bot, -100, str(tmp_path / "x.db"))
        bot.msgs[1] = {"name": backup.FILENAME, "data": gzip.compress(b"not a database")}
        bot.pinned = 1
        assert not await backup.restore(bot, -100, str(tmp_path / "x.db"))
        assert not (tmp_path / "x.db").exists()
    asyncio.run(go())
