"""Talaffuz: tabiiy neyron ovoz (edge-tts) bilan MP3 yaratish va diskda keshlash.

Har bir matn bir marta yaratiladi va storage/tts/ da saqlanadi, keyingi safar
darhol beriladi. Internet yoki xizmat ishlamasa, ilova brauzerning o'z ovoziga
o'tadi — shuning uchun bu modul xato bersa ham hech narsa buzilmaydi.
"""
import asyncio
import hashlib
import logging
import os
from pathlib import Path

log = logging.getLogger(__name__)

VOICE = os.getenv("TTS_VOICE", "en-US-AvaNeural")
RATES = {"word": "-10%", "slow": "-45%", "example": "-5%"}
TIMEOUT = 20
_sem = asyncio.Semaphore(4)
_locks: dict[str, asyncio.Lock] = {}

try:
    import edge_tts
except ImportError:  # pragma: no cover
    edge_tts = None


def _key(text: str, kind: str) -> str:
    return hashlib.sha1(f"{VOICE}|{RATES[kind]}|{text}".encode()).hexdigest()


def cache_path(cache_dir: Path, text: str, kind: str) -> Path:
    return cache_dir / f"{_key(text, kind)}.mp3"


async def synthesize(cache_dir: Path, text: str, kind: str) -> Path | None:
    """MP3 faylga yo'l (keshdan yoki yangi yaratilgan). Iloji bo'lmasa None."""
    if kind not in RATES or not text.strip():
        return None
    path = cache_path(cache_dir, text, kind)
    if path.exists():
        return path
    if edge_tts is None:
        return None
    key = path.stem
    lock = _locks.setdefault(key, asyncio.Lock())
    async with lock:
        if path.exists():
            return path
        cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        try:
            async with _sem:
                comm = edge_tts.Communicate(text, VOICE, rate=RATES[kind])
                await asyncio.wait_for(comm.save(str(tmp)), TIMEOUT)
            if tmp.stat().st_size < 500:
                raise ValueError("bo'sh audio")
            tmp.replace(path)
            return path
        except Exception as e:  # tarmoq, timeout va h.k.
            log.warning("TTS yaratib bo'lmadi (%s): %s", kind, e)
            tmp.unlink(missing_ok=True)
            return None
        finally:
            _locks.pop(key, None)


def warm(cache_dir: Path, items: list[tuple[str, str]]) -> None:
    """Mashg'ulot kartalarining ovozini oldindan, fonda tayyorlab qo'yadi."""
    async def run():
        for text, kind in items:
            if not cache_path(cache_dir, text, kind).exists():
                await synthesize(cache_dir, text, kind)
    asyncio.get_running_loop().create_task(run())
