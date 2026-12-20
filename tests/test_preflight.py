import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from fieldtest import bot, preflight


def test_preflight_returns_public_link():
    client = AsyncMock()
    client.username = "ExampleBot"
    client.get_webhook_info.return_value = SimpleNamespace(url="")
    assert asyncio.run(preflight.verify(client)) == "https://t.me/ExampleBot"
    client.delete_webhook.assert_not_called()


def test_existing_webhook_is_preserved():
    app = AsyncMock()
    app.bot.get_webhook_info.return_value = SimpleNamespace(url="https://example.org/hook")
    with pytest.raises(SystemExit, match="webhook"):
        asyncio.run(bot.setup(app))
    app.bot.delete_webhook.assert_not_called()
    app.bot.set_my_commands.assert_not_called()
