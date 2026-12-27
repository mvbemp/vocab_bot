from aiogram.types import InlineKeyboardButton as B
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
                           ReplyKeyboardMarkup, WebAppInfo)

# main.py ishga tushganda to'ldiradi (WEBAPP_URL berilgan bo'lsa)
WEBAPP_URL = ""

from . import texts as T
from .db import LEVELS

COUNTS = [5, 10, 15]
TIMES = ["07:00", "08:00", "09:00", "10:00", "12:00", "18:00", "19:00", "21:00"]


def _kb(rows: list[list[B]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=rows)


# mode: "ob" - birinchi sozlash, "st" - /settings
def levels(mode: str) -> InlineKeyboardMarkup:
    return _kb([[B(text=lv, callback_data=f"cfg:{mode}:level:{lv}") for lv in LEVELS]])


def counts(mode: str) -> InlineKeyboardMarkup:
    return _kb([[B(text=f"{n} ta" + (" ⭐" if n == 10 else ""),
                   callback_data=f"cfg:{mode}:count:{n}") for n in COUNTS]])


def times(mode: str) -> InlineKeyboardMarkup:
    rows = [[B(text=t + (" ⭐" if t == "09:00" else ""), callback_data=f"cfg:{mode}:time:{t}")
             for t in TIMES[i:i + 4]] for i in range(0, len(TIMES), 4)]
    rows.append([B(text=T.BTN_CUSTOM_TIME, callback_data=f"cfg:{mode}:time:custom")])
    return _kb(rows)


def settings_menu() -> InlineKeyboardMarkup:
    return _kb([
        [B(text=T.BTN_LEVEL, callback_data="set:level")],
        [B(text=T.BTN_COUNT, callback_data="set:count")],
        [B(text=T.BTN_TIME, callback_data="set:time")],
    ])


def start_today() -> InlineKeyboardMarkup:
    return _kb([[B(text=T.BTN_START, callback_data="go:today")]])


def extra_new() -> InlineKeyboardMarkup:
    return _kb([[B(text=T.BTN_EXTRA, callback_data="go:extra")]])


def level_up(next_level: str) -> InlineKeyboardMarkup:
    return _kb([[B(text=T.BTN_LEVEL_UP.format(level=next_level),
                   callback_data=f"lvl:{next_level}")]])


def card_new(sid: int, idx: int) -> InlineKeyboardMarkup:
    return _kb([[B(text=T.BTN_LEARNED, callback_data=f"c:{sid}:{idx}:l")]])


def card_hidden(sid: int, idx: int) -> InlineKeyboardMarkup:
    return _kb([[B(text=T.BTN_SHOW, callback_data=f"c:{sid}:{idx}:r")]])


def card_revealed(sid: int, idx: int) -> InlineKeyboardMarkup:
    return _kb([[B(text=T.BTN_KNOW, callback_data=f"c:{sid}:{idx}:y"),
                 B(text=T.BTN_DONT, callback_data=f"c:{sid}:{idx}:n")]])


def skip() -> InlineKeyboardMarkup:
    return _kb([[B(text=T.BTN_SKIP, callback_data="add:skip")]])


def continue_today() -> InlineKeyboardMarkup:
    return _kb([[B(text=T.BTN_CONTINUE, callback_data="go:today")]])


def merge(*markups) -> InlineKeyboardMarkup:
    rows = []
    for m in markups:
        if m is not None:
            rows.extend(m.inline_keyboard)
    return _kb(rows)


def main_menu() -> ReplyKeyboardMarkup:
    """Pastda doim turadigan asosiy menyu: buyruqlarni yodlash shart emas."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=T.MENU_START)],
            [KeyboardButton(text=T.MENU_STATS), KeyboardButton(text=T.MENU_ADD)],
            [KeyboardButton(text=T.MENU_SETTINGS), KeyboardButton(text=T.MENU_HELP)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def open_app() -> InlineKeyboardMarkup | None:
    """Mini App'ni ochadigan tugma (ilova ulanmagan bo'lsa None)."""
    if not WEBAPP_URL:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=T.WEBAPP_BUTTON, web_app=WebAppInfo(url=WEBAPP_URL))]])
