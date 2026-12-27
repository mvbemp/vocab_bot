import asyncio
from pathlib import Path
import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import (BotCommand, ErrorEvent, MenuButtonDefault, MenuButtonWebApp,
                           TelegramObject, WebAppInfo)

from . import keyboards as K
from . import texts as T
from .config import WORDS_PATH, load_config
from .db import DB
from .handlers import add, menu, misc, session, start
from .scheduler import setup_scheduler
from .webapp import create_app, start_web
from .words import load_words

log = logging.getLogger("vocab_bot")


class UserMiddleware(BaseMiddleware):
    """Har bir yangilanishda foydalanuvchi bazada bo'lishini va faol ekanini ta'minlaydi."""

    def __init__(self, db: DB, default_tz: str):
        self.db = db
        self.default_tz = default_tz

    async def __call__(self, handler: Callable[[TelegramObject, dict], Awaitable[Any]],
                       event: TelegramObject, data: dict) -> Any:
        user = data.get("event_from_user")
        if user and not user.is_bot:
            self.db.ensure_user(user.id, self.default_tz)
        return await handler(event, data)


async def on_error(event: ErrorEvent) -> bool:
    log.exception("Handlerda xato: %s", event.exception, exc_info=event.exception)
    return True


async def main() -> None:
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = load_config()
    db = DB(cfg.db_path)
    words = load_words(WORDS_PATH)
    db.seed_words(words)
    log.info("So'zlar yuklandi: %d ta", len(words))

    bot = Bot(cfg.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(db=db)
    mw = UserMiddleware(db, cfg.default_tz)
    dp.message.outer_middleware(mw)
    dp.callback_query.outer_middleware(mw)
    dp.errors.register(on_error)
    dp.include_routers(menu.router, start.router, add.router, session.router, misc.router)

    await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in T.COMMANDS])
    tts_dir = Path(cfg.db_path).parent / "tts"
    web_runner = await start_web(create_app(db, cfg.bot_token, cfg.default_tz, tts_dir),
                                 cfg.webapp_host, cfg.webapp_port)
    if cfg.webapp_url.startswith("https://"):
        K.WEBAPP_URL = cfg.webapp_url + "/"
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(
            text=T.WEBAPP_BUTTON, web_app=WebAppInfo(url=K.WEBAPP_URL)))
        log.info("Mini App ulandi: %s", K.WEBAPP_URL)
    else:
        if cfg.webapp_url:
            log.warning("WEBAPP_URL https:// bilan boshlanishi kerak — Mini App o'chirildi.")
        await bot.set_chat_menu_button(menu_button=MenuButtonDefault())
    sched = setup_scheduler(bot, db, cfg.evening_time)
    sched.start()
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        sched.shutdown(wait=False)
        await web_runner.cleanup()
        await bot.session.close()
        db.close()


def run() -> None:
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit) as e:
        if isinstance(e, SystemExit) and e.code not in (None, 0):
            raise


if __name__ == "__main__":
    run()
