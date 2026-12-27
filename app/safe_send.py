"""Xabar yuborishda xatolarni ushlaydi: botni bloklagan foydalanuvchi dasturni to'xtatmaydi."""
import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramNetworkError,
    TelegramRetryAfter,
    TelegramServerError,
)

from .db import DB

log = logging.getLogger(__name__)


OK = "ok"          # yuborildi
FAILED = "failed"  # qayta urinishdan foyda yo'q (bloklangan, noto'g'ri so'rov)
RETRY = "retry"    # vaqtinchalik xato (internet, Telegram serveri) — keyinroq qayta urinish kerak


async def send(bot: Bot, db: DB, chat_id: int, text: str, **kwargs) -> str:
    for attempt in range(2):
        try:
            await bot.send_message(chat_id, text, **kwargs)
            return OK
        except TelegramForbiddenError:
            log.info("Foydalanuvchi %s botni bloklagan, nofaol qilindi", chat_id)
            db.set_active(chat_id, False)
            return FAILED
        except TelegramRetryAfter as e:
            if attempt == 0:
                await asyncio.sleep(e.retry_after)
                continue
            log.warning("Flood limit: %s", chat_id)
            return RETRY
        except TelegramBadRequest as e:
            if "chat not found" in str(e).lower():
                db.set_active(chat_id, False)
            log.warning("Xabar yuborilmadi %s: %s", chat_id, e)
            return FAILED
        except (TelegramNetworkError, TelegramServerError) as e:
            log.warning("Tarmoq xatosi, keyinroq qayta urinaman (%s): %s", chat_id, e)
            return RETRY
        except TelegramAPIError as e:
            log.warning("Telegram xatosi %s: %s", chat_id, e)
            return FAILED
        except Exception:  # aiohttp, timeout va boshqa kutilmagan xatolar
            log.exception("Kutilmagan xato, foydalanuvchi %s — keyinroq qayta urinaman", chat_id)
            return RETRY
    return RETRY


async def safe_send(bot: Bot, db: DB, chat_id: int, text: str, **kwargs) -> bool:
    return await send(bot, db, chat_id, text, **kwargs) == OK
