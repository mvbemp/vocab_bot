import asyncio
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

from aiohttp.test_utils import TestClient, TestServer

from app.db import DB
from app.webapp import create_app

TOKEN = "123456:TEST-token"
WORDS = [
    {"word": f"word{chr(97 + i)}", "transcription": "/w/", "translation_uz": f"so'z{i}",
     "example_en": "Example.", "example_uz": "Misol.", "level": "A1"}
    for i in range(12)
]


def init_data(user_id: int, token: str = TOKEN, auth_date: int | None = None) -> str:
    fields = {
        "auth_date": str(auth_date or int(time.time())),
        "query_id": "AAA",
        "user": json.dumps({"id": user_id, "first_name": "Test"}),
    }
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def run(coro_fn):
    async def go():
        db = DB(":memory:")
        db.seed_words(WORDS)
        client = TestClient(TestServer(create_app(db, TOKEN, "Asia/Tashkent")))
        await client.start_server()
        try:
            await coro_fn(client, db)
        finally:
            await client.close()
    asyncio.run(go())


def h(uid: int) -> dict:
    return {"X-Init-Data": init_data(uid)}


def test_rejects_missing_and_forged_signature():
    async def t(c, db):
        assert (await c.get("/api/state")).status == 401
        forged = {"X-Init-Data": init_data(1, token="999:other")}
        assert (await c.get("/api/state", headers=forged)).status == 401
        old = {"X-Init-Data": init_data(1, auth_date=int(time.time()) - 3 * 86400)}
        assert (await c.get("/api/state", headers=old)).status == 401
        assert (await c.get("/api/state", headers=h(1))).status == 200
    run(t)


def test_full_flow_and_no_double_count():
    async def t(c, db):
        st = await (await c.get("/api/state", headers=h(1))).json()
        assert st["onboarded"] is False
        r = await c.post("/api/settings", headers=h(1),
                         json={"level": "A1", "daily_new": 5, "remind_time": "9:30"})
        st = await r.json()
        assert st["onboarded"] and st["remind_time"] == "09:30" and st["plan"]["new"] == 5

        s = await (await c.post("/api/session", headers=h(1), json={"kind": "today"})).json()
        assert len(s["cards"]) == 5 and s["cards"][0]["type"] == "new"
        sid = s["sid"]
        first = await c.post("/api/answer", headers=h(1), json={"sid": sid, "idx": 0, "result": "learn"})
        again = await c.post("/api/answer", headers=h(1), json={"sid": sid, "idx": 0, "result": "learn"})
        assert (await first.json())["counted"] is True
        assert (await again.json())["counted"] is False  # ikki marta bosish hisoblanmaydi
        for i in range(1, 5):
            r = await (await c.post("/api/answer", headers=h(1),
                                    json={"sid": sid, "idx": i, "result": "learn"})).json()
        assert r["finished"] and r["summary"]["learned"] == 5 and r["summary"]["day_done"]
        assert r["state"]["plan"] == {"due": 0, "new": 0}
        assert db.stats(1, db_today(db, 1))["learning"] == 5
    run(t)


def test_other_user_cannot_touch_session():
    async def t(c, db):
        await c.post("/api/settings", headers=h(1), json={"level": "A1"})
        s = await (await c.post("/api/session", headers=h(1), json={"kind": "today"})).json()
        r = await c.post("/api/answer", headers=h(2), json={"sid": s["sid"], "idx": 0, "result": "learn"})
        assert r.status == 404
        assert db.get_session(s["sid"])["pos"] == 0
    run(t)


def test_bad_input_and_add_word():
    async def t(c, db):
        assert (await c.post("/api/settings", headers=h(1), json={"level": "Z9"})).status == 400
        assert (await c.post("/api/settings", headers=h(1), json={"daily_new": 7})).status == 400
        await c.post("/api/settings", headers=h(1), json={"level": "A1"})
        assert (await c.post("/api/add", headers=h(1), json={"word": "привет"})).status == 400
        r = await (await c.post("/api/add", headers=h(1),
                                json={"word": "Sunrise", "translation": "quyosh chiqishi"})).json()
        assert r["status"] == "added"
        r = await (await c.post("/api/add", headers=h(1), json={"word": "sunrise"})).json()
        assert r["status"] == "exists"
        r = await (await c.post("/api/add", headers=h(1), json={"word": "wordd"})).json()
        assert r["status"] == "added" and r["translation"] == "so'z3"  # lug'atdagi so'z
        assert db.find_word("sunrise", 2) is None  # boshqa foydalanuvchiga ko'rinmaydi
    run(t)


def test_index_served():
    async def t(c, db):
        r = await c.get("/")
        assert r.status == 200 and "telegram-web-app.js" in await r.text()
    run(t)


def db_today(db, uid):
    from app.common import user_today
    return user_today(db, uid)


def test_progress_endpoint_tracks_activity():
    async def t(c, db):
        await c.post("/api/settings", headers=h(1), json={"level": "A1", "daily_new": 5})
        s = await (await c.post("/api/session", headers=h(1), json={"kind": "today"})).json()
        for i in range(5):
            await c.post("/api/answer", headers=h(1), json={"sid": s["sid"], "idx": i, "result": "learn"})
        p = await (await c.get("/api/progress", headers=h(1))).json()
        assert len(p["daily"]) == 30 and p["daily"][-1]["learned"] == 5
        assert p["this_week"]["learned"] == 5 and p["last_week"]["learned"] == 0
        assert p["total_words"] == 5 and p["stages"][0] == 5 and p["current_streak"] == 1
        a1 = next(x for x in p["levels"] if x["level"] == "A1")
        assert a1 == {"level": "A1", "total": 12, "seen": 5, "mastered": 0}
        first = next(a for a in p["achievements"] if a["key"] == "first")
        assert first["done"] and not next(a for a in p["achievements"] if a["key"] == "w50")["done"]
        other = await (await c.get("/api/progress", headers=h(2))).json()
        assert other["total_words"] == 0  # boshqa foydalanuvchiniki ko'rinmaydi
    run(t)


def test_closed_session_rejected():
    async def t(c, db):
        await c.post("/api/settings", headers=h(1), json={"level": "A1", "daily_new": 5})
        old = await (await c.post("/api/session", headers=h(1), json={"kind": "today"})).json()
        await c.post("/api/session", headers=h(1), json={"kind": "today"})  # masalan, botda boshlandi
        r = await c.post("/api/answer", headers=h(1), json={"sid": old["sid"], "idx": 0, "result": "learn"})
        assert r.status == 409
    run(t)


def test_tts_access(monkeypatch, tmp_path):
    from app import tts

    async def fake(cache_dir, text, kind):
        p = tmp_path / f"{kind}.mp3"
        p.write_bytes(b"ID3" + text.encode())
        return p
    monkeypatch.setattr(tts, "synthesize", fake)
    monkeypatch.setattr(tts, "warm", lambda *a: None)

    async def t(c, db):
        await c.post("/api/settings", headers=h(1), json={"level": "A1"})
        await c.post("/api/add", headers=h(1), json={"word": "sunrise", "translation": "tong", "example": "Nice sunrise."})
        own = db.find_word("sunrise", 1)["id"]
        r = await c.get(f"/api/tts?w={own}&k=example", headers=h(1))
        assert r.status == 200 and (await r.read()).endswith(b"Nice sunrise.")
        assert (await c.get(f"/api/tts?w={own}&k=word", headers=h(2))).status == 404  # birovning so'zi
        assert (await c.get("/api/tts?w=1&k=word", headers=h(2))).status == 200
        assert (await c.get("/api/tts?w=1&k=hack", headers=h(1))).status == 404
        assert (await c.get("/api/tts?w=1&k=word")).status == 401
    run(t)
