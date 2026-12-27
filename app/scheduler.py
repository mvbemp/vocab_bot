"""Kunlik eslatmalar.

Har daqiqada bitta vazifa ishlaydi va bazadagi holatga qarab qaror qiladi. Bazada
`last_morning_sent` / `last_evening_sent` saqlangani uchun bot qayta ishga
tushganda eslatmalar o'zi tiklanadi va bir kunda takror yuborilmaydi.
"""
import logging
from datetime import datetime, timedelta, timezone

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from . import keyboards as K
from . import texts as T
from .progress import progress
from .common import local_now, today_plan
from .db import DB
from .safe_send import RETRY, send

log = logging.getLogger(__name__)


def due_reminders(user, now: datetime, evening_time: str) -> list[str]:
    """Hozir qaysi eslatmalar vaqti kelgan (hali yuborilmagan)."""
    hm = now.strftime("%H:%M")
    today = now.date().isoformat()
    kinds = []
    if hm >= user["remind_time"] and user["last_morning_sent"] != today:
        kinds.append("morning")
    if (user["remind_time"] < evening_time and hm >= evening_time
            and user["last_evening_sent"] != today):
        kinds.append("evening")
    return kinds


async def process_user(bot: Bot, db: DB, user, evening_time: str, now: datetime | None = None) -> str | None:
    """Bitta foydalanuvchi uchun eslatma. Yuborilgan eslatma turini qaytaradi."""
    now = now or local_now(user["tz"])
    kinds = due_reminders(user, now, evening_time)
    if not kinds:
        return None
    uid = user["user_id"]
    day = now.date()
    due, new = today_plan(db, uid, day)

    prev = {"last_morning_sent": user["last_morning_sent"],
            "last_evening_sent": user["last_evening_sent"]}

    async def deliver(text: str, claimed: list[str]) -> bool:
        status = await send(bot, db, uid, text, reply_markup=K.start_today())
        if status == RETRY:
            # Internet yoki Telegram vaqtincha ishlamadi: belgini qaytaramiz, eslatma yo'qolmaydi.
            for field in claimed:
                db.release_reminder(uid, field, day, prev[field])
        return status == "ok"

    if "morning" in kinds:
        if not db.claim_reminder(uid, "last_morning_sent", day):
            return None
        claimed = ["last_morning_sent"]
        if "evening" in kinds:
            # Bot kechgacha ishlamagan bo'lsa: bitta eslatma yetarli.
            db.claim_reminder(uid, "last_evening_sent", day)
            claimed.append("last_evening_sent")
        if due + new == 0:
            return None
        text = T.REMIND_MORNING.format(due=due, new=new)
        streak = db.current_streak(uid, day)
        if streak:
            text += T.REMIND_STREAK.format(streak=streak)
        if day.weekday() == 0:  # dushanba: o'tgan haftaning qisqa hisoboti
            wk = progress(db, uid, day - timedelta(days=1), days=7)["this_week"]
            if wk["learned"] or wk["reviewed"]:
                text += T.REMIND_WEEKLY.format(**wk)
        return "morning" if await deliver(text, claimed) else None

    if not db.claim_reminder(uid, "last_evening_sent", day):
        return None
    if due + new == 0:
        return None
    ok = await deliver(T.REMIND_EVENING.format(due=due, new=new), ["last_evening_sent"])
    return "evening" if ok else None


async def tick(bot: Bot, db: DB, evening_time: str) -> None:
    for user in db.active_users():
        try:
            await process_user(bot, db, user, evening_time)
        except Exception:
            log.exception("Eslatmada xato, foydalanuvchi %s", user["user_id"])


def setup_scheduler(bot: Bot, db: DB, evening_time: str) -> AsyncIOScheduler:
    sched = AsyncIOScheduler(timezone="UTC")
    sched.add_job(
        tick, "interval", seconds=60, args=(bot, db, evening_time),
        next_run_time=datetime.now(timezone.utc), max_instances=1, coalesce=True,
        misfire_grace_time=30, id="reminders", replace_existing=True,
    )
    return sched
