import asyncio
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import campaigns, content, insights, system, users
from app.bot.dispatcher import create_bot, create_dispatcher
from app.config.settings import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    polling_task = None

    if settings.TELEGRAM_BOT_TOKEN:
        bot = create_bot(settings.TELEGRAM_BOT_TOKEN)
        dp = create_dispatcher()
        app.state.bot = bot
        app.state.dp = dp

        if settings.ENABLE_BOT_POLLING:
            logger.info("Starting Telegram bot in polling mode (development).")
            polling_task = asyncio.create_task(dp.start_polling(bot))
        elif settings.BACKEND_URL and settings.TELEGRAM_WEBHOOK_SECRET:
            webhook_url = f"{settings.BACKEND_URL.rstrip('/')}/webhook/telegram"
            await bot.set_webhook(webhook_url, secret_token=settings.TELEGRAM_WEBHOOK_SECRET)
            logger.info("Telegram webhook registered at %s", webhook_url)
    else:
        logger.warning("TELEGRAM_BOT_TOKEN not set; bot runtime disabled.")

    yield

    if polling_task:
        polling_task.cancel()
    if getattr(app.state, "bot", None):
        await app.state.bot.session.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="PixelHarbor Guide Bot & Admin API",
        version="1.0.0",
        description="Production REST API and Telegram Bot Webhook backend.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(system.router)
    app.include_router(users.router)
    app.include_router(content.router)
    app.include_router(campaigns.router)
    app.include_router(insights.router)
    return app


app = create_app()
