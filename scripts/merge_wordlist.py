"""So'zlar ro'yxatini data/words.json ga qo'shadi.

Fayl formati (har qatorda bitta so'z, ajratuvchi |):
    word|/transkripsiya/|tarjima|English example.|O'zbekcha misol.

Ishlatish:
    python scripts/merge_wordlist.py A1 wordlists/A1.txt

Bazada bor so'zlar o'tkazib yuboriladi va ekranga chiqariladi.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORDS = ROOT / "data" / "words.json"
LEVELS = ["A1", "A2", "B1", "B2", "C1"]


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in LEVELS:
        raise SystemExit(f"Ishlatish: python {sys.argv[0]} <{'|'.join(LEVELS)}> <fayl>")
    level, path = sys.argv[1], Path(sys.argv[2])
    data = json.loads(WORDS.read_text(encoding="utf-8"))
    seen = {w["word"].lower(): w["level"] for w in data}
    added, skipped = 0, []
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 5 or not all(parts):
            raise SystemExit(f"{path}:{ln}: 5 ta to'ldirilgan maydon bo'lishi kerak: {line}")
        word = parts[0]
        if word.lower() in seen:
            skipped.append(f"{word} ({seen[word.lower()]})")
            continue
        seen[word.lower()] = level
        data.append(dict(word=word, transcription=parts[1], translation_uz=parts[2],
                         example_en=parts[3], example_uz=parts[4], level=level))
        added += 1
    WORDS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(1 for w in data if w["level"] == level)
    print(f"{level}: +{added} ta, jami {total} ta")
    if skipped:
        print("Bazada bor edi:", ", ".join(skipped))


if __name__ == "__main__":
    main()
