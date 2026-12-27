"""Shaxsiy rivojlanish: kunlik faollik, darajalar bo'yicha o'sish, xotira bosqichlari, yutuqlar.

Hamma narsa mavjud jadvallardan hisoblanadi (answers + sessions + user_words),
shuning uchun eski foydalanuvchilarning tarixi ham darhol ko'rinadi.
"""
from datetime import date, timedelta

from .db import DB, GLOBAL_OWNER, LEVELS

# (kalit, emoji, nomi, shart turi, chegara)
ACHIEVEMENTS = [
    ("first", "🌱", "Birinchi so'z", "words", 1),
    ("w50", "📗", "50 ta so'z", "words", 50),
    ("w100", "📘", "100 ta so'z", "words", 100),
    ("w300", "📚", "300 ta so'z", "words", 300),
    ("w1000", "🏛", "1000 ta so'z", "words", 1000),
    ("m10", "🎓", "10 ta so'z to'liq yodlandi", "mastered", 10),
    ("m100", "🧠", "100 ta so'z to'liq yodlandi", "mastered", 100),
    ("s3", "🔥", "3 kun ketma-ket", "best_streak", 3),
    ("s7", "⚡", "7 kun ketma-ket", "best_streak", 7),
    ("s30", "🏆", "30 kun ketma-ket", "best_streak", 30),
]


def _longest_run(days: list[date]) -> int:
    best = run = 0
    prev = None
    for d in days:
        run = run + 1 if prev and d == prev + timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    return best


def _current_run(days: set[date], today: date) -> int:
    d = today if today in days else today - timedelta(days=1)
    n = 0
    while d in days:
        n += 1
        d -= timedelta(days=1)
    return n


def progress(db: DB, user_id: int, today: date, days: int = 30) -> dict:
    c = db.conn
    rows = c.execute(
        """SELECT s.day AS day,
                  SUM(a.result = 'learn')   AS learned,
                  SUM(a.result = 'known')   AS known,
                  SUM(a.result = 'unknown') AS unknown
           FROM answers a JOIN sessions s ON s.id = a.session_id
           WHERE s.user_id = ?
           GROUP BY s.day ORDER BY s.day""",
        (user_id,),
    ).fetchall()
    by_day = {date.fromisoformat(r["day"]): r for r in rows}
    active = sorted(by_day)

    start = today - timedelta(days=days - 1)
    daily = []
    for i in range(days):
        d = start + timedelta(days=i)
        r = by_day.get(d)
        daily.append({
            "date": d.isoformat(),
            "learned": (r["learned"] or 0) if r else 0,
            "reviewed": ((r["known"] or 0) + (r["unknown"] or 0)) if r else 0,
        })

    def week_sum(offset: int) -> dict:
        lo, hi = today - timedelta(days=6 + offset), today - timedelta(days=offset)
        sel = [by_day[d] for d in active if lo <= d <= hi]
        return {"learned": sum(r["learned"] or 0 for r in sel),
                "reviewed": sum((r["known"] or 0) + (r["unknown"] or 0) for r in sel),
                "days": len(sel)}

    known = sum(r["known"] or 0 for r in rows)
    unknown = sum(r["unknown"] or 0 for r in rows)

    lvl_rows = c.execute(
        """SELECT w.level AS level, COUNT(*) AS total, COUNT(uw.word_id) AS seen,
                  COALESCE(SUM(uw.mastered), 0) AS mastered
           FROM words w LEFT JOIN user_words uw ON uw.word_id = w.id AND uw.user_id = ?
           WHERE w.owner_id = ? GROUP BY w.level""",
        (user_id, GLOBAL_OWNER),
    ).fetchall()
    lv = {r["level"]: r for r in lvl_rows}
    levels = [{"level": L, "total": lv[L]["total"] if L in lv else 0,
               "seen": lv[L]["seen"] if L in lv else 0,
               "mastered": lv[L]["mastered"] if L in lv else 0} for L in LEVELS]

    st = c.execute(
        """SELECT SUM(mastered = 0 AND stage = 1) s1, SUM(mastered = 0 AND stage = 2) s2,
                  SUM(mastered = 0 AND stage = 3) s3, SUM(mastered = 0 AND stage = 4) s4,
                  SUM(mastered = 1) m, COUNT(*) total
           FROM user_words WHERE user_id = ?""",
        (user_id,),
    ).fetchone()
    stages = [st["s1"] or 0, st["s2"] or 0, st["s3"] or 0, st["s4"] or 0]
    mastered, total_words = st["m"] or 0, st["total"] or 0
    custom = c.execute(
        """SELECT COUNT(*) FROM user_words uw JOIN words w ON w.id = uw.word_id
           WHERE uw.user_id = ? AND w.owner_id = ?""", (user_id, user_id)
    ).fetchone()[0]

    best = _longest_run(active)
    values = {"words": total_words, "mastered": mastered, "best_streak": best}
    achievements = []
    for key, emoji, title, kind, goal in ACHIEVEMENTS:
        have = values[kind]
        achievements.append({"key": key, "emoji": emoji, "title": title,
                             "done": have >= goal, "have": min(have, goal), "goal": goal})

    return {
        "daily": daily,
        "this_week": week_sum(0),
        "last_week": week_sum(7),
        "total_words": total_words,
        "custom_words": custom,
        "mastered": mastered,
        "stages": stages,
        "accuracy": round(known * 100 / (known + unknown)) if known + unknown else None,
        "reviews_total": known + unknown,
        "active_days": len(active),
        "current_streak": _current_run(set(active), today),
        "best_streak": best,
        "levels": levels,
        "achievements": achievements,
    }


def bar(done: int, total: int, width: int = 10) -> str:
    """Matnli progress chizig'i: ▓▓▓▓░░░░░░"""
    filled = round(width * done / total) if total else 0
    return "▓" * filled + "░" * (width - filled)
