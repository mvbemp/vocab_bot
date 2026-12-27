from collections import Counter

from app.config import WORDS_PATH
from app.db import LEVELS
from app.words import load_words


def test_each_level_has_at_least_150_words():
    counts = Counter(w["level"] for w in load_words(WORDS_PATH))
    for lv in LEVELS:
        assert counts[lv] >= 150, (lv, counts[lv])


def test_no_duplicate_words():
    words = [w["word"].lower() for w in load_words(WORDS_PATH)]
    assert len(words) == len(set(words))


def test_all_fields_filled():
    for w in load_words(WORDS_PATH):
        assert w["transcription"].startswith("/") and w["transcription"].endswith("/"), w["word"]
        assert w["word"].lower() in w["example_en"].lower() or len(w["example_en"]) > 5
