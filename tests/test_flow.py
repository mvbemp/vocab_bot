"""Handlerlarni soxta Telegram sessiyasi orqali boshidan oxirigacha tekshirish."""
import asyncio
import itertools
from datetime import datetime, timedelta, timezone

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramForbiddenError
from aiogram.methods import AnswerCallbackQuery, SendMessage, TelegramMethod
from aiogram.types import CallbackQuery, Chat, Message, Update, User

from app.common import user_today
from app.config import WORDS_PATH
from app.db import DB
from app.handlers import add, menu, misc, session, start
from app.main import UserMiddleware
from app.safe_send import safe_send
from app.words import load_words

UID = 4242
_ids = itertools.count(1000)


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls: list[TelegramMethod] = []
        self.blocked = False

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        if self.blocked and isinstance(method, SendMessage):
            raise TelegramForbiddenError(method=method, message="Forbidden: bot was blocked by the user")
        rt = method.__returning__
        if rt is bool:
            return True
        if rt is Message or "Message" in str(rt):
            return Message(message_id=next(_ids), date=datetime.now(timezone.utc),
                           chat=Chat(id=UID, type="private"),
                           text=getattr(method, "text", None) or "x")
        return True

    async def close(self):
        pass

    async def stream_content(self, *a, **k):  # pragma: no cover
        yield b""

    def texts(self):
        return [c.text for c in self.calls if hasattr(c, "text") and c.text]

    def last_markup(self):
        for c in reversed(self.calls):
            m = getattr(c, "reply_markup", None)
            if m is not None:
                return m
        return None


_DP = None


def make():
    global _DP
    db = DB(":memory:")
    db.seed_words(load_words(WORDS_PATH))
    fs = FakeSession()
    bot = Bot("123456:" + "A" * 35, session=fs, default=DefaultBotProperties(parse_mode="HTML"))
    # Routerlar faqat bitta dispatcherga ulanadi, shuning uchun u bir marta yaratiladi;
    # db esa har testda yangi (workflow_data orqali almashtiriladi).
    if _DP is None:
        _DP = Dispatcher()
        _DP.include_routers(menu.router, start.router, add.router, session.router, misc.router)
    _DP.workflow_data["db"] = db
    _DP.message.outer_middleware._middlewares.clear()
    _DP.callback_query.outer_middleware._middlewares.clear()
    mw = UserMiddleware(db, "Asia/Tashkent")
    _DP.message.outer_middleware(mw)
    _DP.callback_query.outer_middleware(mw)
    return db, fs, bot, _DP


def user():
    return User(id=UID, is_bot=False, first_name="Test")


async def send(dp, bot, text):
    msg = Message(message_id=next(_ids), date=datetime.now(timezone.utc),
                  chat=Chat(id=UID, type="private"), from_user=user(), text=text)
    await dp.feed_update(bot, Update(update_id=next(_ids), message=msg))


async def press(dp, bot, data):
    msg = Message(message_id=next(_ids), date=datetime.now(timezone.utc),
                  chat=Chat(id=UID, type="private"), text="card")
    cb = CallbackQuery(id=str(next(_ids)), from_user=user(), chat_instance="1",
                       message=msg, data=data)
    await dp.feed_update(bot, Update(update_id=next(_ids), callback_query=cb))


def buttons(markup):
    return [b.callback_data for row in markup.inline_keyboard for b in row]


def test_full_flow():
    async def run():
        db, fs, bot, dp = make()
        await send(dp, bot, "/start")
        assert "A1" in buttons(fs.last_markup())[0]
        await press(dp, bot, "cfg:ob:level:A1")
        await press(dp, bot, "cfg:ob:count:5")
        await press(dp, bot, "cfg:ob:time:custom")
        await send(dp, bot, "25:00")
        assert any("noto'g'ri" in t for t in fs.texts())
        await send(dp, bot, "7:30")
        u = db.get_user(UID)
        assert u["onboarded"] == 1 and u["remind_time"] == "07:30" and u["daily_new"] == 5

        # Yangi so'zlar
        await send(dp, bot, "/new")
        sess = db.get_session(1)
        assert len(sess["cards"]) == 5
        for i in range(5):
            await press(dp, bot, f"c:1:{i}:l")
            await press(dp, bot, f"c:1:{i}:l")  # ikki marta bosish
        sess = db.get_session(1)
        assert sess["finished"] and sess["learned"] == 5
        assert any("Mashg'ulot tugadi" in t for t in fs.texts())
        assert db.stats(UID, user_today(db, UID))["learning"] == 5

        # Ertangi takrorlash: kunni bir kunga orqaga suramiz
        db.conn.execute("UPDATE user_words SET due_date = date(due_date, '-1 day')")
        await send(dp, bot, "/review")
        sess = db.get_session(2)
        assert [c["d"] for c in sess["cards"]] == ["en", "uz", "en", "uz", "en"]
        for i in range(5):
            await press(dp, bot, f"c:2:{i}:r")
            assert buttons(fs.last_markup()) == [f"c:2:{i}:y", f"c:2:{i}:n"]
            await press(dp, bot, f"c:2:{i}:{'y' if i < 3 else 'n'}")
            await press(dp, bot, f"c:2:{i}:y")  # ikki marta
        sess = db.get_session(2)
        assert sess["correct"] == 3 and sess["wrong"] == 2
        assert any("To'g'ri: <b>3</b>" in t and "Xato: <b>2</b>" in t for t in fs.texts())

        # /add
        await send(dp, bot, "/add")
        await send(dp, bot, "Serendipity")
        await send(dp, bot, "omadli tasodif")
        await press(dp, bot, "add:skip")
        assert db.find_word("serendipity", UID) is not None
        await send(dp, bot, "/add")
        await send(dp, bot, "apple")
        assert any("allaqachon" in t or "lug'atda" in t for t in fs.texts()[-1:])

        # Menyu tugmasi so'z qo'shish o'rtasida bosilsa ham ishlaydi va jarayonni bekor qiladi
        from app import texts as T
        await send(dp, bot, "/add")
        await send(dp, bot, T.MENU_STATS)
        assert "Statistika" in fs.texts()[-1]
        await send(dp, bot, T.MENU_HELP)
        assert "Qanday ishlaydi" in fs.texts()[-1]

        await send(dp, bot, "/stats")
        assert "Statistika" in fs.texts()[-1]
        await send(dp, bot, "/settings")
        await press(dp, bot, "set:level")
        await press(dp, bot, "cfg:st:level:B2")
        assert db.get_user(UID)["level"] == "B2"
        await send(dp, bot, "/help")
        await send(dp, bot, "/today")

        # Bloklangan foydalanuvchi: xato ushlanadi, foydalanuvchi nofaol bo'ladi
        fs.blocked = True
        ok = await safe_send(bot, db, UID, "salom")
        assert ok is False and db.get_user(UID)["active"] == 0
        await bot.session.close()

    asyncio.run(run())


def test_scheduler_no_duplicates_after_restart():
    from zoneinfo import ZoneInfo

    from app.scheduler import process_user

    async def run():
        db, fs, bot, dp = make()
        db.ensure_user(UID)
        db.update_user(UID, level="A1", onboarded=1, remind_time="09:00")
        now = datetime(2026, 5, 10, 9, 1, tzinfo=ZoneInfo("Asia/Tashkent"))
        assert await process_user(bot, db, db.get_user(UID), "20:00", now) == "morning"
        # "Qayta ishga tushirish": yangi DB obyektlari bir xil bazani o'qiydi
        assert await process_user(bot, db, db.get_user(UID), "20:00", now) is None
        evening = now.replace(hour=20, minute=0)
        assert await process_user(bot, db, db.get_user(UID), "20:00", evening) == "evening"
        assert await process_user(bot, db, db.get_user(UID), "20:00", evening + timedelta(minutes=1)) is None
        sent = [t for t in fs.texts() if "takrorlash" in t]
        assert len(sent) == 2 and "10" in sent[0]  # 0 takrorlash va 10 yangi so'z
        await bot.session.close()

    asyncio.run(run())
