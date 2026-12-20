"""Run one polling worker per bot token."""

import asyncio
import logging
import os
from datetime import UTC, datetime
from html import escape
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton as Button
from telegram import InlineKeyboardMarkup as Keyboard
from telegram.constants import ChatType
from telegram.error import BadRequest, InvalidToken, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    Defaults,
    filters,
)

from . import store
from .formatting import DISCLAIMER, question, review, summary
from .preflight import verify
from .questions import LIMIT, SIZE, load_private
from .report import signed
from .scoring import LIMITS, USE

COVER = Path(__file__).parent / "static" / "cover.png"
log = logging.getLogger(__name__)


def button(text, action):
    return Button(text, callback_data=action)


def member(uid):
    return store.vip_until(uid) > store.clock()


def support():
    return escape(os.getenv("SUPPORT") or "the Elite Predators channel administrator")


def menu():
    rows = [
        [button("Begin or resume", "go")],
        [button("Last result", "last"), button("VIP status", "vip")],
    ]
    if os.getenv("CHANNEL_URL"):
        rows.append([Button("Elite Predators", url=os.environ["CHANNEL_URL"])])
    return Keyboard(rows)


async def home(update, context):
    await update.effective_message.reply_photo(
        photo=COVER,
        caption=(
            f"<b>{SIZE} questions   ·   {LIMIT // 60} minutes</b>\n\n"
            "Trace a source, read a map and test a claim against the evidence. No specialist knowledge required.\n\n"
            "Choose one answer per item. Answers lock on selection. The clock keeps running if you leave.\n\n"
            "Everyone gets a written breakdown and explanations. VIP members also receive a digitally signed PDF.\n\n"
            f"<i>IQ-style practice score. {LIMITS}</i>\n{USE}\n/disclaimer   ·   /privacy"
        ),
        reply_markup=menu(),
    )


async def show(uid, context, text, keyboard=None, query=None):
    if query and query.message and query.message.text:
        try:
            await query.edit_message_text(text, reply_markup=keyboard)
            return
        except BadRequest as exc:
            if "not modified" in str(exc).lower():
                return
    await context.bot.send_message(uid, text, reply_markup=keyboard)


async def send_pdf(a, context):
    if not member(a.uid):
        await show(a.uid, context, "Signed reports require active VIP membership. See /vip.")
        return
    try:
        data = await asyncio.to_thread(signed, a)
        await context.bot.send_document(
            a.uid,
            data,
            filename=f"Field-Test-{a.id}.pdf",
            caption="Your signed copy   ·   Elite Predators",
        )
    except Exception as exc:  # noqa: BLE001 - isolate signing and delivery failures
        log.error("Report delivery failed (%s)", type(exc).__name__)
        await show(
            a.uid,
            context,
            f"Your result is saved. Retry with /report or contact {support()}.",
        )


async def display(a, context, query=None, deliver=False):
    if a.finished is None:
        i = len(a.answers)
        prefix = f"answer:{a.id}:{i}:"
        keyboard = Keyboard(
            [
                [button(letter, prefix + str(idx)) for idx, letter in enumerate("ABCD")],
                [button("Skip", prefix + "x"), button("Time left", "clock:" + a.id)],
            ]
        )
        await show(a.uid, context, question(a, store.clock()), keyboard, query)
        return
    rows = [[button("Review answers", f"review:{a.id}:0")]]
    vip = member(a.uid)
    if vip:
        rows.append([button("Signed PDF", "pdf:" + a.id)])
    rows.append([button("New test", "go"), button("VIP status", "vip")])
    await show(a.uid, context, summary(a), Keyboard(rows), query)
    if deliver and vip:
        await send_pdf(a, context)


async def status(uid, context):
    until = store.vip_until(uid)
    if until > store.clock():
        date = datetime.fromtimestamp(until, UTC).strftime("%d %b %Y at %H:%M UTC")
        text = f"<b>VIP membership</b>\nActive until {date}. Use /report to retrieve your latest signed PDF."
    else:
        text = (
            "<b>Standard access</b>\nWritten results and answer reviews are included.\n\n"
            "Already a VIP member? Activate your membership with <code>/redeem YOUR_CODE</code> in this private chat."
        )
    await show(uid, context, text)


async def command(update, context):
    uid = update.effective_user.id
    name = update.message.text.split()[0].split("@")[0].lower()
    if name == "/test":
        await display(store.attempt(uid, start=True), context, deliver=True)
    elif name in ("/result", "/report"):
        a = store.result(uid)
        if not a:
            await show(uid, context, "No completed test yet. Use /test to begin.")
        elif name == "/report":
            await send_pdf(a, context)
        else:
            await display(a, context)
    elif name == "/vip":
        await status(uid, context)
    elif name == "/redeem":
        if member(uid):
            await status(uid, context)
        elif len(context.args) == 1 and store.redeem(uid, context.args[0]):
            await status(uid, context)
            if a := store.result(uid):
                await send_pdf(a, context)
        else:
            await show(
                uid,
                context,
                "No unused membership found. Check your code or use /paysupport.",
            )
    elif name == "/disclaimer":
        await show(uid, context, DISCLAIMER)
    elif name == "/privacy":
        await show(
            uid,
            context,
            "We store your Telegram ID, timing and responses for your current test and last ten results. "
            "Use /erase to remove test history. Payment references and VIP access are separate. "
            f"Telegram retains chat messages under its own settings. For data requests contact {support()}.",
        )
    elif name == "/erase":
        await show(
            uid,
            context,
            "Erase all your saved tests, including any active sitting? VIP access stays active.",
            Keyboard([[button("Erase tests", "erase"), button("Cancel", "cancel")]]),
        )
    else:
        await show(
            uid,
            context,
            f"For payment, membership or report help, contact {support()}. Include your order reference only. Never share a PIN or OTP.",
        )


async def tap(update, context):
    q = update.callback_query
    uid = q.from_user.id
    if not q.message or q.message.chat.type != ChatType.PRIVATE or q.message.chat.id != uid:
        await q.answer("Use the bot in a private chat.")
        return
    await q.answer()
    parts = q.data.split(":")
    action = parts[0]
    if action == "vip":
        return await status(uid, context)
    if action in ("erase", "cancel"):
        if action == "erase":
            store.clear(uid)
        return await show(
            uid,
            context,
            "Tests erased." if action == "erase" else "No changes made.",
            query=q,
        )
    if action in ("answer", "clock", "go"):
        if action == "answer":
            _, aid, i, answer = parts
            a = store.attempt(
                uid,
                aid=aid,
                position=int(i),
                choice=None if answer == "x" else int(answer),
            )
        else:
            a = store.attempt(uid, start=action == "go")
        if a:
            return await display(a, context, q, deliver=True)
        return await show(
            uid,
            context,
            "This sitting has ended. Use /result to see your latest score.",
            query=q,
        )
    a = store.result(uid, None if action == "last" else parts[1])
    if not a:
        return await show(uid, context, "No saved result found. Use /test to begin.")
    if action == "pdf":
        return await send_pdf(a, context)
    if action == "review":
        i = int(parts[2])
        nav = []
        if i:
            nav.append(button("Previous", f"review:{a.id}:{i - 1}"))
        if i < SIZE - 1:
            nav.append(button("Next", f"review:{a.id}:{i + 1}"))
        return await show(
            uid,
            context,
            review(a, i),
            Keyboard([nav, [button("Back to score", "score:" + a.id)]]),
            q,
        )
    await display(a, context, q)


async def expire(context):
    for uid in store.due():
        a = store.attempt(uid)
        if a and a.finished:
            try:
                await display(a, context, deliver=True)
            except TelegramError:
                log.warning("Timed result saved but could not notify recipient")


async def setup(app):
    await verify(app.bot)
    await app.bot.set_my_commands(
        [
            ("start", "Field Test overview"),
            ("test", "Begin or resume"),
            ("result", "Latest result"),
            ("report", "Signed VIP copy"),
            ("vip", "Membership status"),
            ("disclaimer", "Scoring and limits of use"),
            ("privacy", "Saved data"),
            ("erase", "Erase tests"),
            ("paysupport", "Member support"),
        ]
    )
    app.job_queue.run_repeating(expire, interval=10, first=1)
    print(f"Telegram commands registered for @{app.bot.username}", flush=True)


async def error(update, context):
    log.error("Telegram update failed (%s)", type(context.error).__name__)


def main():
    load_dotenv()
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("Set BOT_TOKEN in the worker secret settings before starting.")
    load_private(os.getenv("PRIVATE_BANK"))
    store.init()
    app = (
        Application.builder()
        .token(token)
        .defaults(Defaults(parse_mode="HTML"))
        .post_init(setup)
        .build()
    )
    app.add_handler(CommandHandler("start", home, filters.ChatType.PRIVATE))
    app.add_handler(
        CommandHandler(
            [
                "test",
                "result",
                "vip",
                "report",
                "disclaimer",
                "privacy",
                "redeem",
                "erase",
                "paysupport",
            ],
            command,
            filters.ChatType.PRIVATE,
        )
    )
    app.add_handler(
        CallbackQueryHandler(
            tap,
            pattern=r"^(go|last|vip|erase|cancel|(?:pdf|score|clock):[a-f0-9]{16}|review:[a-f0-9]{16}:(?:[0-9]|1[0-5])|answer:[a-f0-9]{16}:\d{1,2}:[0-3x])$",
        )
    )
    app.add_error_handler(error)
    app.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    try:
        main()
    except InvalidToken:
        # Telegram library exceptions may include the token in the error message.
        raise SystemExit(
            "Invalid BOT_TOKEN. Check the worker secret in your host settings."
        ) from None
