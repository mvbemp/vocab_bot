"""Bot kanalga admin qilinganda: zaxira uchun kerak bo'ladigan kanal ID'sini yozib qo'yadi."""
import logging

from aiogram import Bot, Router
from aiogram.types import ChatMemberUpdated

log = logging.getLogger(__name__)
router = Router()


@router.my_chat_member()
async def on_bot_added(event: ChatMemberUpdated, bot: Bot):
    if event.chat.type not in ("channel", "supergroup", "group"):
        return
    if event.new_chat_member.status != "administrator":
        return
    log.info("Bot %s (%s) ga admin qilindi", event.chat.id, event.chat.title)
    try:
        await bot.send_message(
            event.chat.id,
            "✅ Bot ulandi. Zaxira uchun kanal ID'si:\n"
            f"<code>BACKUP_CHAT_ID={event.chat.id}</code>",
        )
    except Exception as e:  # yozish huquqi bo'lmasa
        log.warning("Kanalga yozib bo'lmadi: %s", e)
