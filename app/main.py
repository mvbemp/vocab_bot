import asyncio
import hashlib
import logging
import os
import signal
from pathlib import Path
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
from aiogram.types import (BotCommand, ErrorEvent, MenuButtonDefault, MenuButtonWebApp,
                           TelegramObject, WebAppInfo)

from . import backup
from . import keyboards as K
from . import texts as T
from .config import WORDS_PATH, load_config
from .db import DB
from .handlers import add, channel, menu, misc, session, start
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


async def keepalive(url: str) -> None:
    """Bepul hostingda (Render) 15 daqiqa so'rov bo'lmasa server uxlaydi — o'zimizni uyg'otib turamiz."""
    import aiohttp
    async with aiohttp.ClientSession() as http:
        while True:
            await asyncio.sleep(600)
            try:
                async with http.get(url + "/health", timeout=aiohttp.ClientTimeout(total=30)) as r:
                    await r.read()
            except Exception as e:
                log.warning("Keepalive so'rovi o'tmadi: %s", e)


async def main() -> None:
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = load_config()
    bot = Bot(cfg.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    if not cfg.use_webhook and os.getenv("FORCE_POLLING") != "1":
        info = await bot.get_webhook_info()
        if info.url:
            # Bot boshqa joyda (masalan Render'da) ishlayapti. Ikkinchi nusxa eslatmalarni takrorlab,
            # eski bazani zaxiraga yozib yubormasligi uchun hech narsaga tegmasdan to'xtaydi.
            log.error("Bot allaqachon %s da ishlayapti — lokal nusxa ishga tushmadi "
                      "(majburlash: FORCE_POLLING=1).", info.url)
            await bot.session.close()
            await asyncio.sleep(3600)
            return

    if cfg.backup_chat_id:
        try:
            await backup.restore(bot, cfg.backup_chat_id, cfg.db_path)
        except Exception:
            # Kanaldan o'qib bo'lmasa, bo'sh baza bilan davom etib zaxirani buzib qo'ymaslik kerak
            log.exception("Bazani kanaldan tiklab bo'lmadi")
            await bot.session.close()
            raise SystemExit("Zaxira kanalidan bazani o'qib bo'lmadi — bot ishga tushmadi.")

    db = DB(cfg.db_path)
    words = load_words(WORDS_PATH)
    db.seed_words(words)
    log.info("So'zlar yuklandi: %d ta", len(words))

    dp = Dispatcher(db=db)
    mw = UserMiddleware(db, cfg.default_tz)
    dp.message.outer_middleware(mw)
    dp.callback_query.outer_middleware(mw)
    dp.errors.register(on_error)
    dp.include_routers(menu.router, start.router, add.router, session.router, misc.router,
                       channel.router)

    await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in T.COMMANDS])
    tts_dir = Path(cfg.db_path).parent / "tts"
    app = create_app(db, cfg.bot_token, cfg.default_tz, tts_dir)
    secret = hashlib.sha256(cfg.bot_token.encode()).hexdigest()[:48]
    if cfg.use_webhook:
        SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=secret).register(app, path="/telegram")
    web_runner = await start_web(app, cfg.webapp_host, cfg.webapp_port)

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
    store = None
    if cfg.backup_chat_id:
        store = backup.TelegramBackup(bot, db, cfg.backup_chat_id)
        await store.init()
        await store.save(force=True)
        sched.add_job(store.save_quietly, "interval", seconds=60, id="backup",
                      max_instances=1, coalesce=True)
    sched.start()
    tasks = []
    try:
        if cfg.use_webhook:
            if not cfg.public_url.startswith("https://"):
                raise SystemExit("Webhook uchun PUBLIC_URL (https://...) kerak.")
            await bot.set_webhook(cfg.public_url + "/telegram", secret_token=secret,
                                  allowed_updates=dp.resolve_used_update_types())
            log.info("Webhook rejimi: %s/telegram", cfg.public_url)
            tasks.append(asyncio.create_task(keepalive(cfg.public_url)))
            stop = asyncio.Event()
            loop = asyncio.get_running_loop()
            for sig in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(sig, stop.set)
            await stop.wait()
        else:
            await bot.delete_webhook()
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        for t in tasks:
            t.cancel()
        sched.shutdown(wait=False)
        if store:
            try:
                await store.save(force=True)
            except Exception:
                log.exception("Oxirgi zaxirani saqlab bo'lmadi")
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
