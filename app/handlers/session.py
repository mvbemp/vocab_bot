"""/today, /new, /review va kartochkalar bilan ishlash."""
import html
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from .. import keyboards as K
from .. import texts as T
from ..common import today_plan, user_today
from ..db import DB, LEVELS
from ..words import next_level

log = logging.getLogger(__name__)
router = Router()

REVIEW_LIMIT = 50
EXTRA_COUNT = 5


def _e(s: str) -> str:
    return html.escape(s or "")


def _example(w) -> str:
    if not w["example_en"]:
        return ""
    return T.CARD_EXAMPLE.format(example_en=_e(w["example_en"]), example_uz=_e(w["example_uz"]))


def render_card(db: DB, sess: dict) -> tuple[str, object]:
    idx = sess["pos"]
    card = sess["cards"][idx]
    w = db.get_word(card["w"])
    n = len(sess["cards"])
    tr = _e(w["transcription"])
    if card["t"] == "new":
        text = T.CARD_NEW.format(i=idx + 1, n=n, word=_e(w["word"]), transcription=tr,
                                 translation=_e(w["translation_uz"])) + _example(w)
        return text, K.card_new(sess["id"], idx)
    if sess["revealed"]:
        answer = T.CARD_ANSWER.format(word=_e(w["word"]), transcription=tr,
                                      translation=_e(w["translation_uz"])) + _example(w)
        return T.CARD_REV_REVEALED.format(i=idx + 1, n=n, answer=answer), K.card_revealed(sess["id"], idx)
    if card["d"] == "en":
        text = T.CARD_REV_EN.format(i=idx + 1, n=n, word=_e(w["word"]))
    else:
        text = T.CARD_REV_UZ.format(i=idx + 1, n=n, translation=_e(w["translation_uz"]))
    return text, K.card_hidden(sess["id"], idx)


def build_cards(review_ids: list[int], new_ids: list[int]) -> list[dict]:
    """Takrorlashlar oldin (eng eskisi birinchi), keyin yangi so'zlar.
    Takrorlash yo'nalishi navbatma-navbat almashadi."""
    cards = [{"w": wid, "t": "rev", "d": "en" if i % 2 == 0 else "uz"}
             for i, wid in enumerate(review_ids)]
    cards += [{"w": wid, "t": "new", "d": "en"} for wid in new_ids]
    return cards


def _level_exhausted_reply(level: str) -> tuple[str, object | None]:
    nxt = next_level(level)
    if nxt:
        return T.LEVEL_EXHAUSTED.format(level=level), K.level_up(nxt)
    return T.ALL_LEVELS_DONE, None


async def start_session(bot: Bot, db: DB, user_id: int, kind: str) -> None:
    user = db.get_user(user_id)
    if not user or not user["onboarded"]:
        await bot.send_message(user_id, T.NEED_START)
        return
    day = user_today(db, user_id)
    level = user["level"]

    review_ids: list[int] = []
    new_ids: list[int] = []
    if kind in ("today", "review"):
        review_ids = db.due_ids(user_id, day, REVIEW_LIMIT)
    if kind in ("today", "new"):
        new_ids = db.pick_new(user_id, level, db.remaining_new(user_id, day))
    if kind == "extra":
        new_ids = db.pick_new(user_id, level, EXTRA_COUNT)

    if not review_ids and not new_ids:
        unseen = db.unseen_count(user_id, level)
        if kind == "review":
            text = T.NO_REVIEW
            nd = db.next_due_date(user_id)
            if nd:
                text += T.NEXT_REVIEW.format(date=nd.strftime("%d.%m.%Y"))
            await bot.send_message(user_id, text)
        elif unseen == 0:
            text, kb = _level_exhausted_reply(level)
            await bot.send_message(user_id, text, reply_markup=kb)
        elif kind == "new":
            await bot.send_message(user_id, T.NEW_DONE_TODAY.format(n=user["daily_new"]),
                                   reply_markup=K.extra_new())
        else:
            await bot.send_message(user_id, T.TODAY_DONE, reply_markup=K.extra_new())
        return

    sid = db.create_session(user_id, kind, day, build_cards(review_ids, new_ids))
    sess = db.get_session(sid)
    text, kb = render_card(db, sess)
    await bot.send_message(user_id, text, reply_markup=kb)


def summary_text(db: DB, user_id: int, sess: dict) -> tuple[str, object | None]:
    day = user_today(db, user_id)
    text = T.SUMMARY
    if sess["learned"]:
        text += T.SUMMARY_NEW.format(n=sess["learned"])
    if sess["correct"] or sess["wrong"]:
        text += T.SUMMARY_REV.format(c=sess["correct"], w=sess["wrong"])
    kb = None
    if db.is_day_complete(user_id, day):
        streak = db.mark_day_done(user_id, day)
        text += T.SUMMARY_DAY_DONE.format(streak=streak)
    else:
        due, new = today_plan(db, user_id, day)
        text += T.SUMMARY_LEFT.format(due=due, new=new)
        kb = K.continue_today()
    user = db.get_user(user_id)
    if db.unseen_count(user_id, user["level"]) == 0:
        extra, lvl_kb = _level_exhausted_reply(user["level"])
        text += "\n\n" + extra
        if lvl_kb:
            kb = K.merge(lvl_kb, kb)
    return text, kb


async def _edit(cb: CallbackQuery, text: str, kb) -> None:
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except TelegramBadRequest as e:
        if "not modified" not in str(e):
            log.warning("Xabarni tahrirlab bo'lmadi: %s", e)
            await cb.message.answer(text, reply_markup=kb)


@router.message(Command("today"))
async def cmd_today(message: Message, bot: Bot, db: DB):
    await start_session(bot, db, message.from_user.id, "today")


@router.message(Command("new"))
async def cmd_new(message: Message, bot: Bot, db: DB):
    await start_session(bot, db, message.from_user.id, "new")


@router.message(Command("review"))
async def cmd_review(message: Message, bot: Bot, db: DB):
    await start_session(bot, db, message.from_user.id, "review")


@router.callback_query(F.data.in_({"go:today", "go:extra"}))
async def cb_go(cb: CallbackQuery, bot: Bot, db: DB):
    await cb.answer()
    try:
        await cb.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    await start_session(bot, db, cb.from_user.id, cb.data.split(":")[1])


@router.callback_query(F.data.startswith("c:"))
async def cb_card(cb: CallbackQuery, db: DB):
    try:
        _, sid, idx, act = cb.data.split(":")
        sid, idx = int(sid), int(idx)
    except ValueError:
        await cb.answer()
        return
    user_id = cb.from_user.id
    sess = db.get_session(sid)
    if not sess or sess["user_id"] != user_id:
        await cb.answer(T.SESSION_GONE, show_alert=True)
        return
    if sess["finished"] or sess["pos"] != idx:
        await cb.answer(T.ALREADY_COUNTED if sess["pos"] > idx else T.SESSION_GONE)
        return

    if act == "r":
        if db.reveal(sid, user_id, idx):
            text, kb = render_card(db, db.get_session(sid))
            await _edit(cb, text, kb)
        await cb.answer()
        return

    result = {"y": "known", "n": "unknown", "l": "learn"}.get(act)
    if result is None:
        await cb.answer()
        return
    if not db.answer(sid, user_id, idx, result, user_today(db, user_id)):
        await cb.answer(T.ALREADY_COUNTED)
        return
    await cb.answer({"known": T.ANS_KNOW, "unknown": T.ANS_DONT, "learn": T.ANS_LEARNED}[result])

    sess = db.get_session(sid)
    if sess["finished"]:
        text, kb = summary_text(db, user_id, sess)
    else:
        text, kb = render_card(db, sess)
    await _edit(cb, text, kb)


@router.callback_query(F.data.startswith("lvl:"))
async def cb_level_up(cb: CallbackQuery, db: DB):
    level = cb.data.split(":")[1]
    if level not in LEVELS:
        await cb.answer()
        return
    db.update_user(cb.from_user.id, level=level)
    await cb.answer()
    try:
        await cb.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    await cb.message.answer(T.LEVEL_CHANGED.format(level=level))
