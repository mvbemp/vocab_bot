"""/add - foydalanuvchi o'z so'zini qo'shadi."""
import html
import re

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import keyboards as K
from .. import texts as T
from ..common import user_today
from ..db import DB, GLOBAL_OWNER

router = Router()
WORD_RE = re.compile(r"^[A-Za-z][A-Za-z '\-]{0,49}$")
NOT_COMMAND = ~F.text.startswith("/")


class AddWord(StatesGroup):
    word = State()
    translation = State()
    example = State()


def normalize_word(text: str) -> str | None:
    w = " ".join((text or "").split())
    return w.lower() if WORD_RE.match(w) else None


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(T.CANCELLED)


@router.message(Command("add"))
async def cmd_add(message: Message, db: DB, state: FSMContext):
    user = db.get_user(message.from_user.id)
    if not user or not user["onboarded"]:
        await message.answer(T.NEED_START)
        return
    await state.set_state(AddWord.word)
    await message.answer(T.ADD_ASK_WORD)


@router.message(StateFilter(AddWord.word), F.text, NOT_COMMAND)
async def on_word(message: Message, db: DB, state: FSMContext):
    user_id = message.from_user.id
    word = normalize_word(message.text)
    if not word:
        await message.answer(T.ADD_BAD_WORD)
        return
    e = html.escape(word)
    if db.find_word(word, user_id):
        await state.clear()
        await message.answer(T.ADD_EXISTS_OWN.format(word=e))
        return
    glob = db.find_word(word, GLOBAL_OWNER)
    if glob:
        await state.clear()
        if db.has_user_word(user_id, glob["id"]):
            await message.answer(T.ADD_EXISTS_LEARNING.format(word=e))
        else:
            db.learn(user_id, glob["id"], user_today(db, user_id))
            await message.answer(T.ADD_FROM_DICT.format(
                word=e, translation=html.escape(glob["translation_uz"])))
        return
    await state.update_data(word=word)
    await state.set_state(AddWord.translation)
    await message.answer(T.ADD_ASK_TRANSLATION.format(word=e))


@router.message(StateFilter(AddWord.translation), F.text, NOT_COMMAND)
async def on_translation(message: Message, state: FSMContext):
    tr = " ".join(message.text.split())
    if not 1 <= len(tr) <= 100:
        await message.answer(T.ADD_BAD_TRANSLATION)
        return
    await state.update_data(translation=tr)
    await state.set_state(AddWord.example)
    await message.answer(T.ADD_ASK_EXAMPLE, reply_markup=K.skip())


async def _save(user_id: int, db: DB, state: FSMContext, example: str) -> str:
    data = await state.get_data()
    await state.clear()
    if "word" not in data or "translation" not in data:
        return T.CANCELLED
    if db.find_word(data["word"], user_id):  # ikki marta bosilsa
        return T.ADD_EXISTS_OWN.format(word=html.escape(data["word"]))
    wid = db.add_custom_word(user_id, data["word"], data["translation"], example_en=example)
    db.learn(user_id, wid, user_today(db, user_id))
    return T.ADD_DONE.format(word=html.escape(data["word"]),
                             translation=html.escape(data["translation"]))


@router.message(StateFilter(AddWord.example), F.text, NOT_COMMAND)
async def on_example(message: Message, db: DB, state: FSMContext):
    await message.answer(await _save(message.from_user.id, db, state, message.text.strip()[:300]))


@router.callback_query(F.data == "add:skip")
async def on_skip(cb: CallbackQuery, db: DB, state: FSMContext):
    await cb.answer()
    if await state.get_state() != AddWord.example.state:
        return
    try:
        await cb.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await cb.message.answer(await _save(cb.from_user.id, db, state, ""))
