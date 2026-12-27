"""/stats va /help."""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from .. import keyboards as K
from .. import texts as T
from ..common import user_today
from ..db import DB

router = Router()


@router.message(Command("stats"))
async def cmd_stats(message: Message, db: DB):
    user = db.get_user(message.from_user.id)
    if not user or not user["onboarded"]:
        await message.answer(T.NEED_START)
        return
    s = db.stats(message.from_user.id, user_today(db, message.from_user.id))
    await message.answer(T.STATS.format(**s))


@router.message(Command("help"))
async def cmd_help(message: Message, db: DB | None = None):
    user = db.get_user(message.from_user.id) if db else None
    kb = K.main_menu() if user and user["onboarded"] else None
    await message.answer(T.HELP, reply_markup=kb)
    if K.open_app():
        await message.answer(T.WEBAPP_HINT, reply_markup=K.open_app())
