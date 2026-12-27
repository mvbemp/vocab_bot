from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.config import WORDS_PATH
from app.db import DB
from app.handlers.session import build_cards
from app.scheduler import due_reminders
from app.words import load_words

D0 = date(2026, 3, 1)
U1, U2 = 111, 222


@pytest.fixture
def db():
    d = DB(":memory:")
    d.seed_words(load_words(WORDS_PATH))
    for uid in (U1, U2):
        d.ensure_user(uid)
        d.update_user(uid, level="A1", daily_new=5, onboarded=1)
    yield d
    d.close()


def learn_session(db, uid, day):
    ids = db.pick_new(uid, "A1", db.remaining_new(uid, day))
    sid = db.create_session(uid, "new", day, build_cards([], ids))
    for i in range(len(ids)):
        assert db.answer(sid, uid, i, "learn", day)
    return ids


def test_new_words_are_unseen_and_limited(db):
    ids = learn_session(db, U1, D0)
    assert len(ids) == 5
    assert db.remaining_new(U1, D0) == 0
    nxt = db.pick_new(U1, "A1", 5)
    assert not set(ids) & set(nxt)


def test_users_are_isolated(db):
    learn_session(db, U1, D0)
    assert db.due_count(U1, D0 + timedelta(days=1)) == 5
    assert db.due_count(U2, D0 + timedelta(days=1)) == 0
    assert db.remaining_new(U2, D0) == 5


def test_double_click_counted_once(db):
    ids = learn_session(db, U1, D0)
    d1 = D0 + timedelta(days=1)
    sid = db.create_session(U1, "review", d1, build_cards(db.due_ids(U1, d1), []))
    assert db.answer(sid, U1, 0, "known", d1) is True
    assert db.answer(sid, U1, 0, "known", d1) is False
    assert db.answer(sid, U1, 0, "unknown", d1) is False
    s = db.get_session(sid)
    assert s["correct"] == 1 and s["wrong"] == 0 and s["pos"] == 1
    assert db.get_user_word(U1, ids[0])["stage"] == 2


def test_other_user_cannot_answer(db):
    learn_session(db, U1, D0)
    d1 = D0 + timedelta(days=1)
    sid = db.create_session(U1, "review", d1, build_cards(db.due_ids(U1, d1), []))
    assert db.answer(sid, U2, 0, "known", d1) is False


def test_new_session_closes_old_one(db):
    learn_session(db, U1, D0)
    d1 = D0 + timedelta(days=1)
    old = db.create_session(U1, "review", d1, build_cards(db.due_ids(U1, d1), []))
    db.create_session(U1, "review", d1, build_cards(db.due_ids(U1, d1), []))
    assert db.answer(old, U1, 0, "known", d1) is False


def test_missed_reviews_come_first(db):
    first = learn_session(db, U1, D0)
    second = learn_session(db, U1, D0 + timedelta(days=3))
    later = D0 + timedelta(days=5)
    due = db.due_ids(U1, later)
    assert due[:5] == first and set(due[5:]) == set(second)


def test_directions_alternate():
    cards = build_cards([1, 2, 3, 4], [5])
    assert [c["d"] for c in cards[:4]] == ["en", "uz", "en", "uz"]
    assert cards[4]["t"] == "new"


def test_streak_and_day_complete(db):
    learn_session(db, U1, D0)
    assert db.is_day_complete(U1, D0)
    assert db.mark_day_done(U1, D0) == 1
    assert db.mark_day_done(U1, D0) == 1
    assert db.mark_day_done(U1, D0 + timedelta(days=1)) == 2
    assert db.current_streak(U1, D0 + timedelta(days=3)) == 0


def test_reminder_claimed_once_per_day(db):
    assert db.claim_reminder(U1, "last_morning_sent", D0) is True
    assert db.claim_reminder(U1, "last_morning_sent", D0) is False
    assert db.claim_reminder(U1, "last_morning_sent", D0 + timedelta(days=1)) is True


def test_due_reminders_logic(db):
    tz = ZoneInfo("Asia/Tashkent")
    user = db.get_user(U1)  # remind_time 09:00
    assert due_reminders(user, datetime(2026, 3, 1, 8, 59, tzinfo=tz), "20:00") == []
    assert due_reminders(user, datetime(2026, 3, 1, 9, 0, tzinfo=tz), "20:00") == ["morning"]
    # Bot 21:00 da qayta ishga tushsa ham, eslatma yo'qolmaydi.
    assert due_reminders(user, datetime(2026, 3, 1, 21, 0, tzinfo=tz), "20:00") == ["morning", "evening"]
    db.update_user(U1, last_morning_sent="2026-03-01")
    user = db.get_user(U1)
    assert due_reminders(user, datetime(2026, 3, 1, 20, 5, tzinfo=tz), "20:00") == ["evening"]
    db.update_user(U1, last_evening_sent="2026-03-01")
    user = db.get_user(U1)
    assert due_reminders(user, datetime(2026, 3, 1, 22, 0, tzinfo=tz), "20:00") == []


def test_level_exhaustion(db):
    total = db.unseen_count(U1, "A1")
    db.update_user(U1, daily_new=total)
    learn_session(db, U1, D0)
    assert db.unseen_count(U1, "A1") == 0
    assert db.remaining_new(U1, D0 + timedelta(days=1)) == 0


def test_custom_word(db):
    wid = db.add_custom_word(U1, "serendipity", "omadli tasodif")
    assert db.learn(U1, wid, D0)
    assert not db.learn(U1, wid, D0)
    assert db.find_word("Serendipity", U1) is not None
    assert db.find_word("serendipity", U2) is None
    # Shaxsiy so'z kunlik yangi so'zlar limitiga kirmaydi.
    assert db.remaining_new(U1, D0) == 5


def test_review_in_two_places_counted_once():
    from datetime import date, timedelta
    db = DB(":memory:")
    db.seed_words([{"word": "apple", "transcription": "", "translation_uz": "olma",
                    "example_en": "", "example_uz": "", "level": "A1"}])
    db.ensure_user(1)
    d0 = date(2026, 1, 1)
    db.learn(1, 1, d0)
    d1 = d0 + timedelta(days=1)
    cards = [{"w": 1, "t": "rev", "d": "en"}]
    s_bot = db.create_session(1, "today", d1, cards)
    assert db.answer(s_bot, 1, 0, "known", d1)
    s_app = db.create_session(1, "today", d1, cards)  # eski ro'yxat bilan boshqa joyda
    assert db.answer(s_app, 1, 0, "known", d1)
    assert db.get_session(s_app)["correct"] == 0  # qayta hisoblanmadi
    assert db.get_user_word(1, 1)["stage"] == 2


def test_reminder_retried_after_network_error():
    import asyncio
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from aiogram.exceptions import TelegramNetworkError
    from aiogram.methods import SendMessage

    from app.scheduler import process_user

    class Bot:
        def __init__(self):
            self.fail, self.sent = True, []

        async def send_message(self, chat_id, text, **kw):
            if self.fail:
                raise TelegramNetworkError(SendMessage(chat_id=chat_id, text=text), "Request timeout error")
            self.sent.append(text)

    db = DB(":memory:")
    db.seed_words([{"word": "apple", "transcription": "", "translation_uz": "olma",
                    "example_en": "", "example_uz": "", "level": "A1"}])
    db.ensure_user(1)
    db.update_user(1, level="A1", onboarded=1, remind_time="19:00")
    now = datetime(2026, 12, 27, 19, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
    bot = Bot()
    assert asyncio.run(process_user(bot, db, db.get_user(1), "20:00", now)) is None
    assert db.get_user(1)["last_morning_sent"] is None  # belgi qaytarildi
    bot.fail = False
    later = now.replace(minute=3)
    assert asyncio.run(process_user(bot, db, db.get_user(1), "20:00", later)) == "morning"
    assert len(bot.sent) == 1 and db.get_user(1)["last_morning_sent"] == "2026-12-27"
    assert asyncio.run(process_user(bot, db, db.get_user(1), "20:00", later)) is None  # takror yo'q
