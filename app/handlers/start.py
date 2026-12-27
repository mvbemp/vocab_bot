"""/start (birinchi sozlash) va /settings."""
import re

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import keyboards as K
from .. import texts as T
from ..common import local_now
from ..db import DB, LEVELS

router = Router()
TIME_RE = re.compile(r"^([01]?\d|2[0-3])[:.]([0-5]\d)$")


class TimeInput(StatesGroup):
    waiting = State()


def parse_time(text: str) -> str | None:
    m = TIME_RE.match((text or "").strip())
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else None


def _settings_text(user) -> str:
    return T.SETTINGS.format(level=user["level"], count=user["daily_new"], time=user["remind_time"])


async def _set_time(db: DB, user_id: int, value: str) -> None:
    user = db.get_user(user_id)
    fields = {"remind_time": value}
    # Vaqt bugun allaqachon o'tgan bo'lsa, bugungi eslatma darhol kelmasin.
    now = local_now(user["tz"])
    if now.strftime("%H:%M") >= value:
        fields["last_morning_sent"] = now.date().isoformat()
    db.update_user(user_id, **fields)


async def _finish_time(bot: Bot, db: DB, user_id: int, mode: str) -> None:
    user = db.get_user(user_id)
    if mode == "ob":
        db.update_user(user_id, onboarded=1)
        await bot.send_message(user_id, T.MENU_HINT, reply_markup=K.main_menu())
        await bot.send_message(
            user_id,
            T.ONBOARD_DONE.format(level=user["level"], count=user["daily_new"],
                                  time=user["remind_time"]),
            reply_markup=K.start_today(),
        )
        if K.open_app():
            await bot.send_message(user_id, T.WEBAPP_HINT, reply_markup=K.open_app())
    else:
        await bot.send_message(user_id, T.SAVED + "\n\n" + _settings_text(user),
                               reply_markup=K.settings_menu())


@router.message(CommandStart())
async def cmd_start(message: Message, db: DB, state: FSMContext):
    await state.clear()
    user = db.get_user(message.from_user.id)
    if user and user["onboarded"]:
        await message.answer(T.WELCOME_BACK, reply_markup=K.main_menu())
        if K.open_app():
            await message.answer(T.WEBAPP_HINT, reply_markup=K.open_app())
        return
    await message.answer(T.WELCOME)
    await message.answer(T.ASK_LEVEL, reply_markup=K.levels("ob"))


@router.message(Command("settings"))
async def cmd_settings(message: Message, db: DB, state: FSMContext):
    await state.clear()
    user = db.get_user(message.from_user.id)
    if not user or not user["onboarded"]:
        await message.answer(T.NEED_START)
        return
    await message.answer(_settings_text(user), reply_markup=K.settings_menu())


@router.callback_query(F.data.startswith("set:"))
async def cb_settings_menu(cb: CallbackQuery):
    what = cb.data.split(":")[1]
    await cb.answer()
    if what == "level":
        await cb.message.edit_text(T.ASK_LEVEL, reply_markup=K.levels("st"))
    elif what == "count":
        await cb.message.edit_text(T.ASK_COUNT, reply_markup=K.counts("st"))
    elif what == "time":
        await cb.message.edit_text(T.ASK_TIME, reply_markup=K.times("st"))


@router.callback_query(F.data.startswith("cfg:"))
async def cb_config(cb: CallbackQuery, bot: Bot, db: DB, state: FSMContext):
    try:
        _, mode, field, value = cb.data.split(":", 3)
    except ValueError:
        await cb.answer()
        return
    user_id = cb.from_user.id
    await cb.answer()
    try:
        await cb.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass

    if field == "level" and value in LEVELS:
        db.update_user(user_id, level=value)
        if mode == "ob":
            await cb.message.edit_text(f"{T.ASK_LEVEL} <b>{value}</b>")
            await cb.message.answer(T.ASK_COUNT, reply_markup=K.counts("ob"))
        else:
            await _finish_time(bot, db, user_id, mode)
    elif field == "count" and value.isdigit() and int(value) in K.COUNTS:
        db.update_user(user_id, daily_new=int(value))
        if mode == "ob":
            await cb.message.edit_text(f"{T.ASK_COUNT} <b>{value} ta</b>")
            await cb.message.answer(T.ASK_TIME, reply_markup=K.times("ob"))
        else:
            await _finish_time(bot, db, user_id, mode)
    elif field == "time":
        if value == "custom":
            await state.set_state(TimeInput.waiting)
            await state.update_data(mode=mode)
            await cb.message.answer(T.ASK_TIME_CUSTOM)
            return
        t = parse_time(value)
        if t:
            await _set_time(db, user_id, t)
            if mode == "ob":
                await cb.message.edit_text(f"{T.ASK_TIME} <b>{t}</b>")
            await _finish_time(bot, db, user_id, mode)


@router.message(StateFilter(TimeInput.waiting), F.text, ~F.text.startswith("/"))
async def on_time_text(message: Message, bot: Bot, db: DB, state: FSMContext):
    t = parse_time(message.text)
    if not t:
        await message.answer(T.BAD_TIME)
        return
    data = await state.get_data()
    await state.clear()
    await _set_time(db, message.from_user.id, t)
    await _finish_time(bot, db, message.from_user.id, data.get("mode", "st"))
