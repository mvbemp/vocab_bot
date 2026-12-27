import json
from pathlib import Path

from .db import LEVELS

REQUIRED = ("word", "transcription", "translation_uz", "example_en", "example_uz", "level")


def load_words(path: Path) -> list[dict]:
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    seen: set[str] = set()
    for i, w in enumerate(items):
        missing = [k for k in REQUIRED if not str(w.get(k, "")).strip()]
        if missing:
            raise ValueError(f"words.json #{i} ({w.get('word')}): bo'sh maydonlar {missing}")
        if w["level"] not in LEVELS:
            raise ValueError(f"words.json #{i}: noto'g'ri daraja {w['level']}")
        key = w["word"].strip().lower()
        if key in seen:
            raise ValueError(f"words.json: takror so'z '{w['word']}'")
        seen.add(key)
    return items


def next_level(level: str) -> str | None:
    i = LEVELS.index(level)
    return LEVELS[i + 1] if i + 1 < len(LEVELS) else None
