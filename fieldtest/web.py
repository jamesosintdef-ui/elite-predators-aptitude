"""Standalone membership checkout. No purchase route or checkout link in Telegram."""

import hashlib
import hmac
import os
import secrets

import httpx
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, render_template, request

from . import store
from .scoring import LIMITS, SIGNATURE, USE

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 131072
store.init()
COOKIE = "__Host-fieldtest"
DURATION = 7 * 86400


def settings():
    try:
        amount = int(os.getenv("VIP_PRICE_INR", "")) * 100
        days = int(os.getenv("VIP_DAYS", "30"))
    except ValueError:
        return None
    required = (
        "SUPPORT",
        "RAZORPAY_KEY_ID",
        "RAZORPAY_KEY_SECRET",
        "RAZORPAY_WEBHOOK_SECRET",
    )
    if (
        not all(os.getenv(key) for key in required)
        or amount < 100
        or days < 1
        or os.getenv("SALES_ENABLED") != "yes"
    ):
        return None
    return amount, days


@app.after_request
def secure(response):
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "strict-origin",
        }
    )
    return response


@app.get("/")
def index():
    cfg = settings()
    return render_template(
        "index.html",
        limits=LIMITS,
        use=USE,
        signature=SIGNATURE,
        price=cfg[0] // 100 if cfg else None,
        days=cfg[1] if cfg else None,
        support=os.getenv("SUPPORT"),
    )


def existing():
    code = request.cookies.get(COOKIE, "")
    with store.transaction() as db:
        row = db.execute(
            """SELECT id,amount,days,uid,payment,payment IN (SELECT payment FROM revoked) AS revoked
             FROM orders WHERE digest=?""",
            (store.digest(code),),
        ).fetchone()
    if not row or row["uid"] or row["revoked"]:
        return {"state": "idle"}
    if row["payment"]:
        return {"state": "paid", "code": code, "order": row["id"]}
    return {
        "state": "pending",
        "order": row["id"],
        "amount": row["amount"],
        "days": row["days"],
    }


@app.get("/status")
def status():
    return existing()


def create_order(amount):
    res = httpx.post(
        "https://api.razorpay.com/v1/orders",
        auth=(os.environ["RAZORPAY_KEY_ID"], os.environ["RAZORPAY_KEY_SECRET"]),
        json={"amount": amount, "currency": "INR", "receipt": secrets.token_hex(16)},
        timeout=10,
    )
    res.raise_for_status()
    order = res.json()
    if order["amount"] != amount or order["currency"] != "INR" or not order["id"]:
        raise ValueError("Unexpected order response")
    return order["id"]


@app.post("/order")
def order():
    if not request.is_json:
        abort(415)
    current = existing()
    if current["state"] == "paid":
        return current
    cfg = settings()
    if not cfg:
        abort(503)
    amount, days = cfg
    key = os.environ["RAZORPAY_KEY_ID"]
    if current["state"] == "pending":
        if current["amount"] != amount or current["days"] != days:
            abort(409)
        return {**current, "key": key}
    try:
        oid = create_order(amount)
    except (httpx.HTTPError, KeyError, ValueError):
        abort(502)
    code = store.new_order(oid, amount, days)
    response = jsonify(state="pending", order=oid, key=key, amount=amount, days=days)
    response.set_cookie(
        COOKIE, code, secure=True, httponly=True, samesite="Lax", max_age=DURATION
    )
    return response


@app.post("/webhooks/razorpay")
def webhook():
    secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")
    if not secret:
        abort(503)
    sig = hmac.new(secret.encode(), request.get_data(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, request.headers.get("X-Razorpay-Signature", "")):
        abort(401)
    event = request.get_json()
    payload = event["payload"]
    if event["event"] == "payment.captured":
        if not store.capture(payload["payment"]["entity"]):
            app.logger.warning("Unmatched payment event. Check Razorpay reconciliation.")
    elif event["event"] == "refund.processed":
        store.revoke(payload["refund"]["entity"]["payment_id"])
    elif event["event"] == "payment.dispute.created":
        store.revoke(payload["dispute"]["entity"]["payment_id"])
    return "", 204
