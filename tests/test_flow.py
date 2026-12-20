import asyncio
import hashlib
import hmac
import json
import random
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation import validate_pdf_signature
from pyhanko_certvalidator import ValidationContext

from fieldtest import bot, store
from fieldtest.formatting import question, review, summary
from fieldtest.questions import BANK, DOMAINS, LIMIT, SIZE, draw
from fieldtest.report import signed
from fieldtest.sample import demo_signer, specimen


@pytest.fixture(autouse=True)
def db(tmp_path, monkeypatch):
    now = [10000000]
    monkeypatch.setattr(store, "clock", lambda: now[0])
    monkeypatch.setenv("DATABASE", str(tmp_path / "test.db"))
    store.init()
    return now


def test_balanced_random_forms():
    seen = set()
    for seed in range(80):
        form = draw(random.Random(seed))
        assert len({k for k, _ in form}) == SIZE
        for d in DOMAINS:
            for tier in [1, 2]:
                assert sum(BANK[k].domain == d and BANK[k].tier == tier for k, _ in form) == 2
        for k, choices in form:
            assert sorted(choices) == [0, 1, 2, 3]
            seen.add(k)
    assert seen == set(BANK)


def test_scoring_restart_and_duplicate_tap():
    a = store.attempt(1, start=True)
    assert store.attempt(1, start=True) == a
    for i, (_, order) in enumerate(a.form):
        assert f"{i + 1:02d} / 16" in question(a, a.started)
        args = (1, False, a.id, i, order.index(0))
        a = store.attempt(*args)
        if i < 15:
            assert store.attempt(*args) == a
    assert a.correct == SIZE and a.finished and store.result(1, a.id) == a
    assert store.result(2, a.id) is None
    assert store.attempt(1, aid=a.id, position=15, choice=0) is None
    b = store.attempt(1, start=True)
    assert store.attempt(1, aid=a.id, position=0, choice=2) == b
    assert "100%" in summary(a)
    for i, (key, _) in enumerate(a.form):
        assert BANK[key].why in review(a, i)
    store.clear(1)
    assert store.result(1) is None and store.attempt(1) is None


def test_timeout_and_skips(db):
    a = store.attempt(1, True)
    store.attempt(1, aid=a.id, position=0, choice=None)
    db[0] += LIMIT
    assert store.due() == [1]
    a = store.attempt(1, aid=a.id, position=1, choice=a.form[1][1].index(0))
    assert a.finished == a.deadline and a.correct == 0 and a.skipped == 16
    assert "Unanswered" in review(a, 7) and "Time elapsed" in summary(a)
    assert not store.due()


@pytest.fixture
def client(monkeypatch):
    from fieldtest import web

    for key, value in {
        "RAZORPAY_KEY_ID": "rzp_test_example",
        "RAZORPAY_KEY_SECRET": "test",
        "RAZORPAY_WEBHOOK_SECRET": "hook",
        "VIP_PRICE_INR": "99",
        "VIP_DAYS": "30",
        "SUPPORT": "support",
        "SALES_ENABLED": "yes",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(web, "create_order", lambda amount: "order_1")
    return web.app.test_client()


payment = {
    "id": "pay_1",
    "order_id": "order_1",
    "amount": 9900,
    "method": "upi",
    "status": "captured",
    "captured": True,
    "currency": "INR",
}


def event(client, kind="payment.captured", payload=None, secret=b"hook"):
    body = json.dumps(
        {"event": kind, "payload": payload or {"payment": {"entity": payment}}}
    ).encode()
    sig = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return client.post(
        "/webhooks/razorpay",
        data=body,
        content_type="application/json",
        headers={"X-Razorpay-Signature": sig},
    )


def test_checkout_membership_and_refund(client, db):
    assert "₹99" in client.get("/").text
    assert client.post("/order", data="").status_code == 415
    order = client.post("/order", json={"amount": 1}).json
    assert order["amount"] == 9900 and "code" not in order
    assert client.post("/order", json={}).json == order
    assert event(client, secret=b"wrong").status_code == 401
    assert "code" not in client.get("/status").json
    for _ in range(2):
        assert event(client).status_code == 204
    assert client.application.test_client().get("/status").json == {"state": "idle"}
    code = client.get("/status").json["code"]
    assert store.redeem(1, code)
    assert not store.redeem(2, code) and not store.redeem(1, code)
    assert client.get("/status").json == {"state": "idle"}
    assert bot.member(1) and not bot.member(2)
    db[0] += 30 * 86400
    assert not bot.member(1)
    db[0] -= 1
    assert bot.member(1)
    assert (
        event(
            client, "refund.processed", {"refund": {"entity": {"payment_id": "pay_1"}}}
        ).status_code
        == 204
    )
    event(client)
    assert not bot.member(1)


@pytest.mark.parametrize(
    "change",
    [
        {"amount": 1},
        {"method": "card"},
        {"order_id": "other"},
        {"currency": "USD"},
        {"captured": False},
        {"status": "authorized"},
    ],
)
def test_invalid_capture(change):
    code = store.new_order("order_1", 9900, 30)
    assert not store.capture({**payment, **change})
    assert not store.redeem(3, code)


def test_refund_arrives_first():
    code = store.new_order("order_1", 9900, 30)
    store.revoke("pay_1")
    assert not store.capture(payment)
    assert not store.redeem(1, code)


def test_no_sales_by_default(client, monkeypatch):
    monkeypatch.delenv("SALES_ENABLED")
    assert "currently closed" in client.get("/").text
    assert client.post("/order", json={}).status_code == 503


def test_valid_signature_and_tamper_detection():
    signer = demo_signer()
    data = signed(specimen(), signer, True)

    def validate(doc):
        reader = PdfFileReader(BytesIO(doc))
        ctx = ValidationContext(trust_roots=[signer.signing_cert], allow_fetching=False)
        return validate_pdf_signature(
            reader.embedded_signatures[0], signer_validation_context=ctx
        )

    assert validate(data).bottom_line
    assert b"Elite Predators" in data
    assert not validate(data.replace(b"Elite Predators", b"Other Predators", 1)).intact


def test_private_chat_flow(monkeypatch):
    context = SimpleNamespace(bot=AsyncMock())
    q = SimpleNamespace(
        from_user=SimpleNamespace(id=1),
        message=SimpleNamespace(chat=SimpleNamespace(type="private", id=1), text=None),
        answer=AsyncMock(),
        edit_message_text=AsyncMock(),
        data="go",
    )
    update = SimpleNamespace(callback_query=q)

    def click(data):
        q.data = data
        asyncio.run(bot.tap(update, context))

    click("go")
    q.message.text = "item"
    a = store.attempt(1)
    for i in range(16):
        click(f"answer:{a.id}:{i}:0")
    assert "Assessment complete" in q.edit_message_text.call_args.args[0]
    assert not context.bot.send_document.called
    click(f"pdf:{a.id}")
    assert not context.bot.send_document.called
    code = store.new_order("order_1", 9900, 30)
    store.capture(payment)
    assert store.redeem(1, code)
    monkeypatch.setattr(bot, "signed", lambda a: b"report")
    click(f"pdf:{a.id}")
    context.bot.send_document.assert_awaited_once()
    q.from_user.id = 2
    click(f"pdf:{a.id}")
    context.bot.send_document.assert_awaited_once()


def test_encrypted_production_path(tmp_path, monkeypatch):
    import secrets

    from cryptography import x509
    from cryptography.hazmat.primitives import serialization as ser
    from cryptography.hazmat.primitives.serialization import pkcs12

    demo = demo_signer()
    key = ser.load_der_private_key(demo.signing_key.dump(), password=None)
    cert = x509.load_der_x509_certificate(demo.signing_cert.dump())
    password = secrets.token_urlsafe(24)
    path = tmp_path / "sample.p12"
    path.write_bytes(
        pkcs12.serialize_key_and_certificates(
            b"test", key, cert, None, ser.BestAvailableEncryption(password.encode())
        )
    )
    monkeypatch.setenv("SIGNING_P12", str(path))
    monkeypatch.setenv("SIGNING_PASSWORD", password)
    signature = PdfFileReader(BytesIO(signed(specimen()))).embedded_signatures[0]
    assert signature.signer_cert.dump() == demo.signing_cert.dump()


def test_private_question_bank(tmp_path, monkeypatch):
    from fieldtest import questions

    monkeypatch.setattr(questions, "BANK", BANK.copy())
    monkeypatch.setattr(questions, "POOL", set(BANK))
    path = tmp_path / "private.json"
    records = [
        {
            "key": f"{d}-{tier}-private{i}",
            "prompt": "Example",
            "answers": "1|2|3|4",
            "why": "Example",
        }
        for d in DOMAINS
        for tier in (1, 2)
        for i in (1, 2)
    ]
    path.write_text(json.dumps(records))
    questions.load_private(path)
    assert all("private" in key for key, _ in draw())
    assert set(BANK).issubset(questions.BANK)
