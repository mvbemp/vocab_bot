"""/stats va /help."""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from .. import keyboards as K
from .. import texts as T
from ..common import user_today
from ..db import DB
from ..progress import bar, progress

router = Router()


@router.message(Command("stats"))
async def cmd_stats(message: Message, db: DB):
    user = db.get_user(message.from_user.id)
    if not user or not user["onboarded"]:
        await message.answer(T.NEED_START)
        return
    uid = message.from_user.id
    day = user_today(db, uid)
    s = db.stats(uid, day)
    text = T.STATS.format(**s) + progress_text(db, uid, day, s["level"])
    await message.answer(text, reply_markup=K.open_app())


def progress_text(db: DB, uid: int, day, level: str) -> str:
    p = progress(db, uid, day, days=7)
    lv = next((x for x in p["levels"] if x["level"] == level), None)
    if not lv:
        return ""
    tw, lw = p["this_week"], p["last_week"]
    now_n, prev_n = tw["learned"] + tw["reviewed"], lw["learned"] + lw["reviewed"]
    trend = T.TREND_UP if now_n > prev_n else T.TREND_DOWN if now_n < prev_n else ""
    text = T.PROGRESS.format(
        level=level, bar=bar(lv["seen"], lv["total"]),
        pct=round(lv["seen"] * 100 / lv["total"]) if lv["total"] else 0,
        seen=lv["seen"], total=lv["total"], w_learned=tw["learned"],
        w_reviewed=tw["reviewed"], trend=trend, best=p["best_streak"],
        active=p["active_days"])
    if p["accuracy"] is not None:
        text += T.PROGRESS_ACC.format(acc=p["accuracy"])
    nxt = next((a for a in p["achievements"] if not a["done"]), None)
    if nxt:
        text += T.PROGRESS_NEXT.format(**nxt)
    return text


@router.message(Command("help"))
async def cmd_help(message: Message, db: DB | None = None):
    user = db.get_user(message.from_user.id) if db else None
    kb = K.main_menu() if user and user["onboarded"] else None
    await message.answer(T.HELP, reply_markup=kb)
    if K.open_app():
        await message.answer(T.WEBAPP_HINT, reply_markup=K.open_app())
