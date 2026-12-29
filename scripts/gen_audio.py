"""Lug'at so'zlari uchun neyron ovoz fayllarini tayyorlaydi (Telegram Serverless'da Mini App bilan birga joylanadi).

serverless/webapp/a/<id>.mp3  — so'z, serverless/webapp/a/<id>e.mp3 — misol gap.
Ishlatish: .venv/bin/python scripts/gen_audio.py [limit]
"""
import asyncio
import json
import shutil
import sys
from pathlib import Path

from app import tts

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "serverless" / "webapp" / "a"
CACHE = ROOT / "storage" / "tts"


async def one(wid: int, text: str, kind: str, suffix: str) -> bool:
    dst = OUT / f"{wid}{suffix}.mp3"
    if dst.exists() and dst.stat().st_size > 500:
        return True
    path = await tts.synthesize(CACHE, text, kind)
    if not path:
        return False
    shutil.copyfile(path, dst)
    return True


async def main(limit: int | None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    words = json.loads((ROOT / "data" / "words.json").read_text(encoding="utf-8"))[:limit]
    jobs = []
    for i, w in enumerate(words, start=1):
        jobs.append(one(i, w["word"], "word", ""))
        if w["example_en"]:
            jobs.append(one(i, w["example_en"], "example", "e"))
    ok = 0
    for n, f in enumerate(asyncio.as_completed(jobs), 1):
        ok += await f
        if n % 200 == 0:
            print(f"{n}/{len(jobs)}", flush=True)
    print(f"tayyor: {ok}/{len(jobs)}")


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else None))
