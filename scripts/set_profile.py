"""Botning rasmi va tavsifini o'rnatadi (token .env dan olinadi).

    python scripts/set_profile.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aiogram import Bot  # noqa: E402
from aiogram.types import FSInputFile, InputProfilePhotoStatic  # noqa: E402

from app.config import BASE_DIR, load_config  # noqa: E402

DESCRIPTION = (
    "🇬🇧 Ingliz tili so'zlarini kuniga 5–10 daqiqada yodlang.\n\n"
    "• 3000 ga yaqin so'z: A1 dan C1 gacha, tarjima va misollar bilan\n"
    "• Aqlli takrorlash: so'z 1, 2, 7 va 30 kundan keyin qaytariladi\n"
    "• Har kuni o'zim eslataman\n"
    "• 📈 Rivojlanishingizni kunma-kun ko'rsatib boraman\n\n"
    "Boshlash uchun «Start» tugmasini bosing 👇"
)
SHORT = "Ingliz tili so'zlarini oson yodlang: aqlli takrorlash, eslatmalar va rivojlanish statistikasi 📈"


async def main() -> None:
    cfg = load_config()
    bot = Bot(cfg.bot_token)
    try:
        photo = FSInputFile(BASE_DIR / "assets" / "avatar.png")
        await bot.set_my_profile_photo(photo=InputProfilePhotoStatic(photo=photo))
        await bot.set_my_description(description=DESCRIPTION)
        await bot.set_my_short_description(short_description=SHORT)
        me = await bot.get_me()
        print(f"Tayyor: @{me.username} rasmi va tavsifi yangilandi.")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
