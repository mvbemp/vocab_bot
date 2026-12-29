"""Lug'at va eski bazadagi ma'lumotlarni Telegram Serverless bazasiga ko'chiradi.

Oldin: cd serverless && npx tgcloud login && npx tgcloud push && npx tgcloud migrate --yes
Ishlatish: .venv/bin/python scripts/migrate_to_serverless.py [storage/bot.db]
"""
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVERLESS = ROOT / "serverless"
TABLES = ["words", "users", "user_words", "sessions", "answers"]
CHUNK = {"words": 120, "sessions": 40}


def run(table: str, rows: list[dict]) -> None:
    payload = json.dumps({"table": table, "rows": rows}, ensure_ascii=False)
    res = subprocess.run(["npx", "tgcloud", "run", "tasks/importRows", payload],
                         cwd=SERVERLESS, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"{table}: xato\n{res.stdout}\n{res.stderr}")


def main(db_path: str) -> None:
    c = sqlite3.connect(db_path)
    c.row_factory = sqlite3.Row
    for table in TABLES:
        cols = [r[1] for r in c.execute(f"PRAGMA table_info({table})")]
        order = "id" if "id" in cols else "rowid"
        rows = [dict(r) for r in c.execute(f"SELECT * FROM {table} ORDER BY {order}")]
        size = CHUNK.get(table, 200)
        for i in range(0, len(rows), size):
            run(table, rows[i:i + size])
        print(f"{table}: {len(rows)} ta", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "storage" / "bot.db"))
