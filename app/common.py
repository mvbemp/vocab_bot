from datetime import date, datetime
from zoneinfo import ZoneInfo

from .db import DB


def local_now(tz: str) -> datetime:
    try:
        return datetime.now(ZoneInfo(tz))
    except Exception:
        return datetime.now(ZoneInfo("Asia/Tashkent"))


def user_today(db: DB, user_id: int) -> date:
    user = db.get_user(user_id)
    return local_now(user["tz"] if user else "Asia/Tashkent").date()


def today_plan(db: DB, user_id: int, day: date) -> tuple[int, int]:
    """(takrorlashlar soni, yangi so'zlar soni) bugun uchun."""
    return db.due_count(user_id, day), db.remaining_new(user_id, day)
