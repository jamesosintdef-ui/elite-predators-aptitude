import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from fieldtest import bot
from fieldtest.formatting import summary
from fieldtest.sample import specimen
from fieldtest.scoring import LABEL, LIMITS, RULE, SIGNATURE, USE, practice_score


@pytest.mark.parametrize(
    ("correct", "skipped", "expected"),
    [(0, 16, None), (0, 0, 60), (1, 15, 65), (8, 0, 100), (13, 2, 125), (16, 0, 140)],
)
def test_points(correct, skipped, expected):
    assert practice_score(correct, skipped) == expected


def test_report_disclosures():
    a = specimen()
    text = summary(a)
    for phrase in (LABEL, "125", "13 / 16", LIMITS, RULE, USE, "/disclaimer"):
        assert phrase in text
    a.answers = []
    assert "N/A" in summary(a)


def test_disclaimer_command_does_not_require_a_sitting():
    update = SimpleNamespace(
        effective_user=SimpleNamespace(id=18), message=SimpleNamespace(text="/disclaimer")
    )
    context = SimpleNamespace(bot=AsyncMock())
    asyncio.run(bot.command(update, context))
    uid, text = context.bot.send_message.call_args.args
    assert uid == 18
    for phrase in (LIMITS, RULE, USE, SIGNATURE, "/privacy", "/paysupport"):
        assert phrase in text
