"""Xabar yuborishda xatolarni ushlaydi: botni bloklagan foydalanuvchi dasturni to'xtatmaydi."""
import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)

from .db import DB

log = logging.getLogger(__name__)


async def safe_send(bot: Bot, db: DB, chat_id: int, text: str, **kwargs) -> bool:
    for attempt in range(2):
        try:
            await bot.send_message(chat_id, text, **kwargs)
            return True
        except TelegramForbiddenError:
            log.info("Foydalanuvchi %s botni bloklagan, nofaol qilindi", chat_id)
            db.set_active(chat_id, False)
            return False
        except TelegramRetryAfter as e:
            if attempt == 0:
                await asyncio.sleep(e.retry_after)
                continue
            log.warning("Flood limit: %s", chat_id)
            return False
        except TelegramBadRequest as e:
            if "chat not found" in str(e).lower():
                db.set_active(chat_id, False)
            log.warning("Xabar yuborilmadi %s: %s", chat_id, e)
            return False
        except TelegramAPIError as e:
            log.warning("Telegram xatosi %s: %s", chat_id, e)
            return False
        except Exception:  # tarmoq va boshqa kutilmagan xatolar
            log.exception("Kutilmagan xato, foydalanuvchi %s", chat_id)
            return False
    return False
