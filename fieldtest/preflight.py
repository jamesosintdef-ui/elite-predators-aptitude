"""Read-only Telegram checks before starting the VPS poller."""

import asyncio
import os

from dotenv import load_dotenv
from telegram import Bot
from telegram.error import InvalidToken, TelegramError


async def verify(bot):
    info = await bot.get_webhook_info()
    if info.url:
        raise SystemExit(
            "This bot already has a webhook. Use a dedicated BotFather bot or retire "
            "the previous deployment first. The webhook was left intact."
        )
    return f"https://t.me/{bot.username}"


async def check():
    load_dotenv()
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("Missing BOT_TOKEN.")
    try:
        async with Bot(token) as bot:
            print(await verify(bot))
    except InvalidToken:
        raise SystemExit("Invalid BOT_TOKEN. Check your BotFather token.") from None
    except TelegramError as exc:
        raise SystemExit(
            f"Telegram check failed ({type(exc).__name__}). Check outbound HTTPS."
        ) from None


if __name__ == "__main__":
    asyncio.run(check())
