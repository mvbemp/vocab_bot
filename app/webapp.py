"""Telegram Mini App: veb-sahifa va JSON API.

Bot bilan bir xil baza va bir xil SRS algoritmi ishlatiladi, shuning uchun
botda va ilovada natijalar doim bir xil. Har bir so'rov Telegram bergan
initData imzosi bilan tekshiriladi — boshqa odamning ma'lumotiga kirib bo'lmaydi.
"""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from aiohttp import web
from aiogram.utils.web_app import safe_parse_webapp_init_data

from .common import local_now, today_plan, user_today
from .db import DB, GLOBAL_OWNER, LEVELS
from .handlers.add import normalize_word
from .handlers.session import EXTRA_COUNT, REVIEW_LIMIT, build_cards
from .handlers.start import parse_time
from .progress import progress
from . import tts
from .words import next_level

log = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).resolve().parent.parent / "webapp"
MAX_AGE = 24 * 3600  # initData shuncha soniyadan eski bo'lsa rad etiladi
DB_KEY = web.AppKey("db", DB)
TOKEN_KEY = web.AppKey("token", str)
TZ_KEY = web.AppKey("tz", str)
TTS_DIR_KEY = web.AppKey("tts_dir", Path)


class ApiError(web.HTTPException):
    def __init__(self, status: int, message: str):
        self.status_code = status
        super().__init__(text=json.dumps({"error": message}, ensure_ascii=False),
                         content_type="application/json")


def _user_id(request: web.Request) -> int:
    init = request.headers.get("X-Init-Data", "")
    try:
        data = safe_parse_webapp_init_data(request.app[TOKEN_KEY], init)
    except ValueError:
        raise ApiError(401, "Ilovani Telegram ichidan oching.")
    if not data.user:
        raise ApiError(401, "Foydalanuvchi aniqlanmadi.")
    if (datetime.now(timezone.utc) - data.auth_date).total_seconds() > MAX_AGE:
        raise ApiError(401, "Sessiya eskirdi. Ilovani qayta oching.")
    db = request.app[DB_KEY]
    db.ensure_user(data.user.id, request.app[TZ_KEY])
    return data.user.id


async def _body(request: web.Request) -> dict:
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ApiError(400, "Noto'g'ri so'rov.")
    if not isinstance(body, dict):
        raise ApiError(400, "Noto'g'ri so'rov.")
    return body


def _state(db: DB, uid: int) -> dict:
    user = db.get_user(uid)
    day = user_today(db, uid)
    due, new = today_plan(db, uid, day) if user["onboarded"] else (0, 0)
    st = db.stats(uid, day)
    return {
        "today": day.isoformat(),
        "onboarded": bool(user["onboarded"]),
        "level": user["level"],
        "daily_new": user["daily_new"],
        "remind_time": user["remind_time"],
        "levels": LEVELS,
        "plan": {"due": due, "new": new},
        "stats": st,
        "next_level": next_level(user["level"]) if user["level"] and st["unseen"] == 0 else None,
        "next_review": (lambda d: d.isoformat() if d else None)(db.next_due_date(uid)),
    }


def _card(db: DB, idx: int, card: dict) -> dict:
    w = db.get_word(card["w"])
    return {
        "idx": idx, "id": w["id"], "type": card["t"], "dir": card["d"],
        "word": w["word"], "transcription": w["transcription"] or "",
        "translation": w["translation_uz"], "example_en": w["example_en"] or "",
        "example_uz": w["example_uz"] or "",
    }


async def api_state(request: web.Request) -> web.Response:
    uid = _user_id(request)
    return web.json_response(_state(request.app[DB_KEY], uid))


async def api_settings(request: web.Request) -> web.Response:
    uid = _user_id(request)
    db = request.app[DB_KEY]
    body = await _body(request)
    fields: dict = {}
    if "level" in body:
        if body["level"] not in LEVELS:
            raise ApiError(400, "Noto'g'ri daraja.")
        fields["level"] = body["level"]
    if "daily_new" in body:
        if body["daily_new"] not in (5, 10, 15):
            raise ApiError(400, "Kunlik so'zlar soni 5, 10 yoki 15 bo'lishi kerak.")
        fields["daily_new"] = body["daily_new"]
    if "remind_time" in body:
        t = parse_time(str(body["remind_time"]))
        if not t:
            raise ApiError(400, "Vaqtni SS:DD ko'rinishida kiriting, masalan 08:30.")
        fields["remind_time"] = t
        now = local_now(db.get_user(uid)["tz"])
        if now.strftime("%H:%M") >= t:  # bugungi eslatma darhol kelib qolmasin
            fields["last_morning_sent"] = now.date().isoformat()
    user = db.get_user(uid)
    if not user["onboarded"] and not (fields.get("level") or user["level"]):
        raise ApiError(400, "Darajani tanlang.")
    fields["onboarded"] = 1
    db.update_user(uid, **fields)
    return web.json_response(_state(db, uid))


async def api_session(request: web.Request) -> web.Response:
    uid = _user_id(request)
    db = request.app[DB_KEY]
    body = await _body(request)
    kind = body.get("kind", "today")
    if kind not in ("today", "review", "extra"):
        raise ApiError(400, "Noto'g'ri tur.")
    user = db.get_user(uid)
    if not user["onboarded"]:
        raise ApiError(400, "Avval sozlamalarni tanlang.")
    day = user_today(db, uid)
    review_ids = db.due_ids(uid, day, REVIEW_LIMIT) if kind in ("today", "review") else []
    if kind == "today":
        new_ids = db.pick_new(uid, user["level"], db.remaining_new(uid, day))
    elif kind == "extra":
        new_ids = db.pick_new(uid, user["level"], EXTRA_COUNT)
    else:
        new_ids = []
    cards = build_cards(review_ids, new_ids)
    if not cards:
        return web.json_response({"sid": None, "cards": [], "state": _state(db, uid)})
    sid = db.create_session(uid, kind, day, cards)
    out = [_card(db, i, c) for i, c in enumerate(cards)]
    items = []
    for c in out:
        items.append((c["word"], "word"))
        if c["example_en"]:
            items.append((c["example_en"], "example"))
    tts.warm(request.app[TTS_DIR_KEY], items)
    return web.json_response({"sid": sid, "cards": out})


async def api_answer(request: web.Request) -> web.Response:
    uid = _user_id(request)
    db = request.app[DB_KEY]
    body = await _body(request)
    try:
        sid, idx, result = int(body["sid"]), int(body["idx"]), str(body["result"])
    except (KeyError, TypeError, ValueError):
        raise ApiError(400, "Noto'g'ri so'rov.")
    if result not in ("known", "unknown", "learn"):
        raise ApiError(400, "Noto'g'ri javob.")
    sess = db.get_session(sid)
    if not sess or sess["user_id"] != uid:
        raise ApiError(404, "Mashg'ulot topilmadi.")
    day = user_today(db, uid)
    counted = db.answer(sid, uid, idx, result, day)
    if not counted and sess["pos"] <= idx:
        # Mashg'ulot boshqa joyda (bot yoki boshqa oyna) yangisi bilan almashtirilgan.
        raise ApiError(409, "Bu mashg'ulot yopilgan. Qaytadan boshlang.")
    sess = db.get_session(sid)
    out = {"counted": counted, "finished": bool(sess["finished"])}
    if sess["finished"]:
        streak = db.mark_day_done(uid, day) if db.is_day_complete(uid, day) else None
        out["summary"] = {"learned": sess["learned"], "correct": sess["correct"],
                          "wrong": sess["wrong"], "day_done": streak is not None,
                          "streak": streak}
        out["state"] = _state(db, uid)
    return web.json_response(out)


async def api_add(request: web.Request) -> web.Response:
    uid = _user_id(request)
    db = request.app[DB_KEY]
    body = await _body(request)
    word = normalize_word(str(body.get("word", "")))
    translation = str(body.get("translation", "")).strip()[:200]
    example = str(body.get("example", "")).strip()[:300]
    if not word:
        raise ApiError(400, "So'zni lotin harflarida yozing (masalan: sunrise).")
    day = user_today(db, uid)
    if db.find_word(word, uid):
        return web.json_response({"status": "exists"})
    glob = db.find_word(word, GLOBAL_OWNER)
    if glob:
        if db.has_user_word(uid, glob["id"]):
            return web.json_response({"status": "exists"})
        db.learn(uid, glob["id"], day)
        return web.json_response({"status": "added", "translation": glob["translation_uz"]})
    if not translation:
        raise ApiError(400, "Tarjimasini yozing.")
    wid = db.add_custom_word(uid, word, translation, example_en=example)
    db.learn(uid, wid, day)
    return web.json_response({"status": "added", "translation": translation})


async def api_progress(request: web.Request) -> web.Response:
    uid = _user_id(request)
    db = request.app[DB_KEY]
    return web.json_response(progress(db, uid, user_today(db, uid), days=30))


async def api_tts(request: web.Request) -> web.StreamResponse:
    uid = _user_id(request)
    db = request.app[DB_KEY]
    kind = request.query.get("k", "word")
    try:
        wid = int(request.query.get("w", ""))
    except ValueError:
        raise ApiError(400, "Noto'g'ri so'rov.")
    w = db.get_word(wid)
    if not w or w["owner_id"] not in (GLOBAL_OWNER, uid) or kind not in tts.RATES:
        raise ApiError(404, "Topilmadi.")
    text = w["example_en"] if kind == "example" else w["word"]
    path = await tts.synthesize(request.app[TTS_DIR_KEY], text, kind)
    if not path:
        raise ApiError(503, "Ovoz hozircha mavjud emas.")
    return web.FileResponse(path, headers={"Content-Type": "audio/mpeg",
                                           "Cache-Control": "private, max-age=604800"})


async def health(request: web.Request) -> web.Response:
    return web.Response(text="ok")


async def index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(STATIC_DIR / "index.html",
                            headers={"Cache-Control": "no-cache"})


def db_dir_default() -> str:
    return str(Path(__file__).resolve().parent.parent / "storage" / "tts")


def create_app(db: DB, bot_token: str, default_tz: str,
               tts_dir: Path | None = None) -> web.Application:
    app = web.Application(client_max_size=64 * 1024)
    app[DB_KEY] = db
    app[TOKEN_KEY] = bot_token
    app[TZ_KEY] = default_tz
    app[TTS_DIR_KEY] = tts_dir or Path(db_dir_default())
    app.router.add_get("/", index)
    app.router.add_get("/health", health)
    app.router.add_get("/api/state", api_state)
    app.router.add_post("/api/settings", api_settings)
    app.router.add_post("/api/session", api_session)
    app.router.add_post("/api/answer", api_answer)
    app.router.add_post("/api/add", api_add)
    app.router.add_get("/api/progress", api_progress)
    app.router.add_get("/api/tts", api_tts)
    return app


async def start_web(app: web.Application, host: str, port: int) -> web.AppRunner:
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, host, port).start()
    log.info("Mini App serveri: http://%s:%d", host, port)
    return runner
