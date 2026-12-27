import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
WORDS_PATH = BASE_DIR / "data" / "words.json"


@dataclass(frozen=True)
class Config:
    bot_token: str
    db_path: str
    default_tz: str
    evening_time: str
    webapp_url: str
    webapp_host: str
    webapp_port: int
    public_url: str
    use_webhook: bool
    backup_chat_id: int | None


def load_config() -> Config:
    load_dotenv(BASE_DIR / ".env")
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "BOT_TOKEN topilmadi. .env.example faylini .env nomi bilan nusxalang "
            "va BotFather bergan tokenni yozing."
        )
    db_path = os.getenv("DB_PATH", "storage/bot.db")
    if not os.path.isabs(db_path):
        db_path = str(BASE_DIR / db_path)
    public_url = (os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
    webapp_url = (os.getenv("WEBAPP_URL") or public_url).strip().rstrip("/")
    backup = os.getenv("BACKUP_CHAT_ID", "").strip()
    return Config(
        bot_token=token,
        db_path=db_path,
        default_tz=os.getenv("DEFAULT_TZ", "Asia/Tashkent"),
        evening_time=os.getenv("EVENING_TIME", "20:00"),
        webapp_url=webapp_url,
        # Render o'zi PORT va RENDER_EXTERNAL_URL beradi
        webapp_host="0.0.0.0" if os.getenv("PORT") else os.getenv("WEBAPP_HOST", "127.0.0.1"),
        webapp_port=int(os.getenv("PORT") or os.getenv("WEBAPP_PORT", "8080")),
        public_url=public_url,
        use_webhook=os.getenv("USE_WEBHOOK", "1" if os.getenv("RENDER_EXTERNAL_URL") else "0") == "1",
        backup_chat_id=int(backup) if backup.lstrip("-").isdigit() else None,
    )
