"""SQLite ombori. Barcha ma'lumotlar user_id bo'yicha ajratilgan."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

from . import srs

LEVELS = ["A1", "A2", "B1", "B2", "C1"]
GLOBAL_OWNER = 0

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id           INTEGER PRIMARY KEY,
    level             TEXT,
    daily_new         INTEGER NOT NULL DEFAULT 10,
    remind_time       TEXT    NOT NULL DEFAULT '09:00',
    tz                TEXT    NOT NULL DEFAULT 'Asia/Tashkent',
    onboarded         INTEGER NOT NULL DEFAULT 0,
    active            INTEGER NOT NULL DEFAULT 1,
    last_morning_sent TEXT,
    last_evening_sent TEXT,
    streak            INTEGER NOT NULL DEFAULT 0,
    last_done_date    TEXT,
    created_at        TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS words (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    word           TEXT    NOT NULL COLLATE NOCASE,
    transcription  TEXT    NOT NULL DEFAULT '',
    translation_uz TEXT    NOT NULL,
    example_en     TEXT    NOT NULL DEFAULT '',
    example_uz     TEXT    NOT NULL DEFAULT '',
    level          TEXT    NOT NULL,
    owner_id       INTEGER NOT NULL DEFAULT 0,
    UNIQUE (word, owner_id)
);

CREATE TABLE IF NOT EXISTS user_words (
    user_id     INTEGER NOT NULL,
    word_id     INTEGER NOT NULL REFERENCES words(id),
    stage       INTEGER NOT NULL,
    due_date    TEXT,
    learned_on  TEXT    NOT NULL,
    last_review TEXT,
    mastered    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, word_id)
);
CREATE INDEX IF NOT EXISTS idx_uw_due ON user_words (user_id, mastered, due_date);

CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    kind       TEXT    NOT NULL,
    day        TEXT    NOT NULL,
    cards      TEXT    NOT NULL,
    pos        INTEGER NOT NULL DEFAULT 0,
    revealed   INTEGER NOT NULL DEFAULT 0,
    correct    INTEGER NOT NULL DEFAULT 0,
    wrong      INTEGER NOT NULL DEFAULT 0,
    learned    INTEGER NOT NULL DEFAULT 0,
    finished   INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS answers (
    session_id INTEGER NOT NULL,
    card_index INTEGER NOT NULL,
    result     TEXT    NOT NULL,
    PRIMARY KEY (session_id, card_index)
);
"""

USER_FIELDS = {
    "level", "daily_new", "remind_time", "tz", "onboarded", "active",
    "last_morning_sent", "last_evening_sent", "streak", "last_done_date",
}


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


class DB:
    def __init__(self, path: str = ":memory:"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        if path != ":memory:":
            self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)

    @contextmanager
    def tx(self) -> Iterator[sqlite3.Connection]:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield self.conn
        except BaseException:
            self.conn.execute("ROLLBACK")
            raise
        else:
            self.conn.execute("COMMIT")

    def close(self) -> None:
        self.conn.close()

    # ---------- so'zlar ----------
    def seed_words(self, items: list[dict]) -> None:
        with self.tx() as c:
            for w in items:
                c.execute(
                    """INSERT INTO words (word, transcription, translation_uz,
                                          example_en, example_uz, level, owner_id)
                       VALUES (?, ?, ?, ?, ?, ?, 0)
                       ON CONFLICT (word, owner_id) DO UPDATE SET
                         transcription = excluded.transcription,
                         translation_uz = excluded.translation_uz,
                         example_en = excluded.example_en,
                         example_uz = excluded.example_uz,
                         level = excluded.level""",
                    (w["word"], w["transcription"], w["translation_uz"],
                     w["example_en"], w["example_uz"], w["level"]),
                )

    def get_word(self, word_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM words WHERE id = ?", (word_id,)).fetchone()

    def find_word(self, word: str, owner_id: int) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM words WHERE word = ? AND owner_id = ?", (word.strip(), owner_id)
        ).fetchone()

    def add_custom_word(self, user_id: int, word: str, translation: str,
                        example_en: str = "", example_uz: str = "",
                        transcription: str = "") -> int:
        cur = self.conn.execute(
            """INSERT INTO words (word, transcription, translation_uz, example_en,
                                  example_uz, level, owner_id)
               VALUES (?, ?, ?, ?, ?, 'custom', ?)""",
            (word.strip(), transcription, translation.strip(), example_en.strip(),
             example_uz.strip(), user_id),
        )
        return cur.lastrowid

    def has_user_word(self, user_id: int, word_id: int) -> bool:
        return self.conn.execute(
            "SELECT 1 FROM user_words WHERE user_id = ? AND word_id = ?", (user_id, word_id)
        ).fetchone() is not None

    def unseen_count(self, user_id: int, level: str) -> int:
        return self.conn.execute(
            """SELECT COUNT(*) FROM words w
               WHERE w.owner_id = 0 AND w.level = ?
                 AND NOT EXISTS (SELECT 1 FROM user_words uw
                                 WHERE uw.user_id = ? AND uw.word_id = w.id)""",
            (level, user_id),
        ).fetchone()[0]

    def pick_new(self, user_id: int, level: str, limit: int) -> list[int]:
        """Foydalanuvchi darajasidan u hali ko'rmagan so'zlar (ro'yxat tartibida)."""
        if limit <= 0:
            return []
        rows = self.conn.execute(
            """SELECT w.id FROM words w
               WHERE w.owner_id = 0 AND w.level = ?
                 AND NOT EXISTS (SELECT 1 FROM user_words uw
                                 WHERE uw.user_id = ? AND uw.word_id = w.id)
               ORDER BY w.id LIMIT ?""",
            (level, user_id, limit),
        ).fetchall()
        return [r[0] for r in rows]

    # ---------- foydalanuvchilar ----------
    def ensure_user(self, user_id: int, default_tz: str = "Asia/Tashkent") -> None:
        self.conn.execute(
            """INSERT INTO users (user_id, tz, created_at) VALUES (?, ?, ?)
               ON CONFLICT (user_id) DO UPDATE SET active = 1 WHERE active = 0""",
            (user_id, default_tz, datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )

    def get_user(self, user_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()

    def update_user(self, user_id: int, **fields) -> None:
        bad = set(fields) - USER_FIELDS
        if bad:
            raise ValueError(f"Noma'lum maydonlar: {bad}")
        if not fields:
            return
        cols = ", ".join(f"{k} = ?" for k in fields)
        self.conn.execute(f"UPDATE users SET {cols} WHERE user_id = ?", (*fields.values(), user_id))

    def set_active(self, user_id: int, active: bool) -> None:
        self.conn.execute("UPDATE users SET active = ? WHERE user_id = ?", (int(active), user_id))

    def active_users(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM users WHERE onboarded = 1 AND active = 1"
        ).fetchall()

    def claim_reminder(self, user_id: int, field: str, day: date) -> bool:
        """Eslatmani shu kun uchun 'band qiladi'. Bir kunda faqat bir marta True."""
        if field not in ("last_morning_sent", "last_evening_sent"):
            raise ValueError(field)
        cur = self.conn.execute(
            f"""UPDATE users SET {field} = ?
                WHERE user_id = ? AND ({field} IS NULL OR {field} != ?)""",
            (day.isoformat(), user_id, day.isoformat()),
        )
        return cur.rowcount == 1

    def release_reminder(self, user_id: int, field: str, day: date, previous: str | None) -> None:
        """Yuborilmay qolgan eslatmaning belgisini qaytaradi — keyingi daqiqada qayta urinadi."""
        if field not in ("last_morning_sent", "last_evening_sent"):
            raise ValueError(field)
        self.conn.execute(f"UPDATE users SET {field} = ? WHERE user_id = ? AND {field} = ?",
                          (previous, user_id, day.isoformat()))

    # ---------- kunlik hisob ----------
    def learned_today(self, user_id: int, day: date) -> int:
        return self.conn.execute(
            """SELECT COUNT(*) FROM user_words uw JOIN words w ON w.id = uw.word_id
               WHERE uw.user_id = ? AND uw.learned_on = ? AND w.owner_id = 0""",
            (user_id, day.isoformat()),
        ).fetchone()[0]

    def remaining_new(self, user_id: int, day: date) -> int:
        user = self.get_user(user_id)
        if not user or not user["level"]:
            return 0
        left = max(0, user["daily_new"] - self.learned_today(user_id, day))
        return min(left, self.unseen_count(user_id, user["level"]))

    def due_ids(self, user_id: int, day: date, limit: int = 1000) -> list[int]:
        """Muddati kelgan va o'tib ketgan so'zlar: eng eskisi birinchi."""
        rows = self.conn.execute(
            """SELECT word_id FROM user_words
               WHERE user_id = ? AND mastered = 0 AND due_date <= ?
               ORDER BY due_date, stage, word_id LIMIT ?""",
            (user_id, day.isoformat(), limit),
        ).fetchall()
        return [r[0] for r in rows]

    def due_count(self, user_id: int, day: date) -> int:
        return self.conn.execute(
            """SELECT COUNT(*) FROM user_words
               WHERE user_id = ? AND mastered = 0 AND due_date <= ?""",
            (user_id, day.isoformat()),
        ).fetchone()[0]

    def next_due_date(self, user_id: int) -> date | None:
        row = self.conn.execute(
            "SELECT MIN(due_date) FROM user_words WHERE user_id = ? AND mastered = 0",
            (user_id,),
        ).fetchone()
        return _d(row[0])

    def is_day_complete(self, user_id: int, day: date) -> bool:
        return self.due_count(user_id, day) == 0 and self.remaining_new(user_id, day) == 0

    # ---------- o'rganish va takrorlash ----------
    def _learn(self, c: sqlite3.Connection, user_id: int, word_id: int, day: date) -> bool:
        st = srs.start(day)
        cur = c.execute(
            """INSERT OR IGNORE INTO user_words
               (user_id, word_id, stage, due_date, learned_on, mastered)
               VALUES (?, ?, ?, ?, ?, 0)""",
            (user_id, word_id, st.stage, st.due.isoformat(), day.isoformat()),
        )
        return cur.rowcount == 1

    def learn(self, user_id: int, word_id: int, day: date) -> bool:
        with self.tx() as c:
            return self._learn(c, user_id, word_id, day)

    def _review(self, c: sqlite3.Connection, user_id: int, word_id: int,
                known: bool, day: date) -> bool:
        row = c.execute(
            "SELECT * FROM user_words WHERE user_id = ? AND word_id = ?", (user_id, word_id)
        ).fetchone()
        if row is None:
            return False
        state = srs.CardState(row["stage"], _d(row["due_date"]), bool(row["mastered"]))
        if not srs.is_due(state, day):
            return False
        new = srs.review(state, known, day)
        c.execute(
            """UPDATE user_words SET stage = ?, due_date = ?, mastered = ?, last_review = ?
               WHERE user_id = ? AND word_id = ?""",
            (new.stage, new.due.isoformat() if new.due else None, int(new.mastered),
             day.isoformat(), user_id, word_id),
        )
        return True

    def review(self, user_id: int, word_id: int, known: bool, day: date) -> bool:
        with self.tx() as c:
            return self._review(c, user_id, word_id, known, day)

    def get_user_word(self, user_id: int, word_id: int) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM user_words WHERE user_id = ? AND word_id = ?", (user_id, word_id)
        ).fetchone()

    # ---------- mashg'ulotlar ----------
    def create_session(self, user_id: int, kind: str, day: date, cards: list[dict]) -> int:
        with self.tx() as c:
            # Eski tugallanmagan mashg'ulotlar yopiladi: ularning tugmalari endi ishlamaydi.
            c.execute("UPDATE sessions SET finished = 1 WHERE user_id = ? AND finished = 0",
                      (user_id,))
            cur = c.execute(
                """INSERT INTO sessions (user_id, kind, day, cards, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (user_id, kind, day.isoformat(), json.dumps(cards),
                 datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
            return cur.lastrowid

    def get_session(self, session_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            return None
        d = dict(row)
        d["cards"] = json.loads(d["cards"])
        return d

    def reveal(self, session_id: int, user_id: int, idx: int) -> bool:
        cur = self.conn.execute(
            """UPDATE sessions SET revealed = 1
               WHERE id = ? AND user_id = ? AND pos = ? AND finished = 0 AND revealed = 0""",
            (session_id, user_id, idx),
        )
        return cur.rowcount == 1

    def answer(self, session_id: int, user_id: int, idx: int, result: str, day: date) -> bool:
        """Kartaga javob. Bir karta uchun faqat bir marta hisoblanadi.

        result: 'known' | 'unknown' | 'learn'
        """
        if result not in ("known", "unknown", "learn"):
            raise ValueError(result)
        with self.tx() as c:
            row = c.execute(
                "SELECT cards, pos FROM sessions WHERE id = ? AND user_id = ? AND finished = 0",
                (session_id, user_id),
            ).fetchone()
            if row is None or row["pos"] != idx:
                return False
            cards = json.loads(row["cards"])
            card = cards[idx]
            if result == "learn" and card["t"] != "new":
                return False
            if result != "learn" and card["t"] != "rev":
                return False
            cur = c.execute(
                "INSERT OR IGNORE INTO answers (session_id, card_index, result) VALUES (?, ?, ?)",
                (session_id, idx, result),
            )
            if cur.rowcount == 0:
                return False
            counts = True
            if result == "learn":
                self._learn(c, user_id, card["w"], day)
            else:
                # So'z shu kuni boshqa joyda (bot/ilova) takrorlangan bo'lsa, qayta hisoblanmaydi.
                counts = self._review(c, user_id, card["w"], result == "known", day)
            finished = int(idx + 1 >= len(cards))
            c.execute(
                """UPDATE sessions SET pos = pos + 1, revealed = 0,
                       correct = correct + ?, wrong = wrong + ?, learned = learned + ?,
                       finished = ?
                   WHERE id = ?""",
                (int(counts and result == "known"), int(counts and result == "unknown"),
                 int(result == "learn"), finished, session_id),
            )
            return True

    # ---------- statistika ----------
    def mark_day_done(self, user_id: int, day: date) -> int:
        user = self.get_user(user_id)
        last = _d(user["last_done_date"])
        if last == day:
            return user["streak"]
        streak = user["streak"] + 1 if last == day - timedelta(days=1) else 1
        self.update_user(user_id, streak=streak, last_done_date=day.isoformat())
        return streak

    def current_streak(self, user_id: int, day: date) -> int:
        user = self.get_user(user_id)
        last = _d(user["last_done_date"])
        if last and last >= day - timedelta(days=1):
            return user["streak"]
        return 0

    def stats(self, user_id: int, day: date) -> dict:
        row = self.conn.execute(
            """SELECT SUM(mastered = 1) AS mastered, SUM(mastered = 0) AS learning
               FROM user_words WHERE user_id = ?""",
            (user_id,),
        ).fetchone()
        user = self.get_user(user_id)
        return {
            "mastered": row["mastered"] or 0,
            "learning": row["learning"] or 0,
            "due": self.due_count(user_id, day),
            "streak": self.current_streak(user_id, day),
            "level": user["level"],
            "unseen": self.unseen_count(user_id, user["level"]) if user["level"] else 0,
        }
