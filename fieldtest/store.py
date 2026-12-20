"""Transactional state shared by the polling bot and web membership service."""

import hashlib
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

from .questions import BANK, DOMAINS, LIMIT, SIZE, draw


def clock():
    return int(time.time())


@contextmanager
def transaction():
    path = Path(os.getenv("DATABASE", "data/fieldtest.sqlite"))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


def init():
    with transaction() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS attempts(
          id TEXT PRIMARY KEY, uid INTEGER NOT NULL, started INTEGER NOT NULL,
          finished INTEGER, payload TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS active ON attempts(uid) WHERE finished IS NULL;
        CREATE INDEX IF NOT EXISTS history ON attempts(uid, finished);
        CREATE TABLE IF NOT EXISTS orders(
          id TEXT PRIMARY KEY, digest TEXT UNIQUE NOT NULL, amount INTEGER NOT NULL,
          days INTEGER NOT NULL, payment TEXT UNIQUE, uid INTEGER, expires INTEGER
        );
        CREATE INDEX IF NOT EXISTS membership ON orders(uid,expires);
        CREATE TABLE IF NOT EXISTS revoked(payment TEXT PRIMARY KEY);
        """)


@dataclass
class Attempt:
    id: str
    uid: int
    started: int
    form: list
    answers: list
    finished: int | None = None

    @property
    def deadline(self):
        return self.started + LIMIT

    @property
    def scores(self):
        marks = dict.fromkeys(DOMAINS, 0)
        for (key, order), choice in zip(self.form, self.answers, strict=False):
            if choice is not None and order[choice] == 0:
                marks[BANK[key].domain] += 1
        return marks

    @property
    def correct(self):
        return sum(self.scores.values())

    @property
    def skipped(self):
        return SIZE - sum(a is not None for a in self.answers)

    @property
    def advice(self):
        if self.correct == SIZE:
            return "Perfect run. Try a fresh set and explain each choice before selecting it."
        if self.skipped >= SIZE // 2:
            return "Aim for one minute per item. Skip a difficult item before it slows the next one."
        scores = self.scores
        return DOMAINS[min(scores, key=scores.get)][1]


def save(db, a):
    db.execute(
        """INSERT INTO attempts VALUES (?,?,?,?,?)
      ON CONFLICT(id) DO UPDATE SET finished=excluded.finished,payload=excluded.payload""",
        (a.id, a.uid, a.started, a.finished, json.dumps(asdict(a))),
    )
    db.execute(
        """DELETE FROM attempts WHERE uid=? AND finished IS NOT NULL AND id NOT IN
       (SELECT id FROM attempts WHERE uid=? AND finished IS NOT NULL ORDER BY finished DESC,rowid DESC LIMIT 10)""",
        (a.uid, a.uid),
    )


def attempt(uid, start=False, aid=None, position=None, choice=None):
    """Atomic submit, resume or begin. Replayed taps can't answer a later item."""
    with transaction() as db:
        row = db.execute(
            "SELECT payload FROM attempts WHERE uid=? AND finished IS NULL", (uid,)
        ).fetchone()
        now = clock()
        if not row:
            if not start:
                return None
            a = Attempt(secrets.token_hex(8), uid, now, draw(), [])
            save(db, a)
            return a
        a = Attempt(**json.loads(row[0]))
        if now >= a.deadline:
            a.finished = a.deadline
        elif aid == a.id and position == len(a.answers) and choice in (0, 1, 2, 3, None):
            a.answers.append(choice)
            if len(a.answers) == SIZE:
                a.finished = now
        else:
            return a
        save(db, a)
        return a


def due():
    with transaction() as db:
        return [
            r[0]
            for r in db.execute(
                "SELECT uid FROM attempts WHERE finished IS NULL AND started<=?",
                (clock() - LIMIT,),
            )
        ]


def result(uid, aid=None):
    with transaction() as db:
        row = db.execute(
            """SELECT payload FROM attempts WHERE uid=? AND finished IS NOT NULL
         AND (? IS NULL OR id=?) ORDER BY finished DESC,rowid DESC LIMIT 1""",
            (uid, aid, aid),
        ).fetchone()
        return Attempt(**json.loads(row[0])) if row else None


def clear(uid):
    with transaction() as db:
        db.execute("DELETE FROM attempts WHERE uid=?", (uid,))


def digest(code):
    return hashlib.sha256(code.strip().encode()).hexdigest()


def new_order(order, amount, days):
    code = secrets.token_urlsafe(24)
    with transaction() as db:
        db.execute(
            "INSERT INTO orders(id,digest,amount,days) VALUES(?,?,?,?)",
            (order, digest(code), amount, days),
        )
    return code


def capture(p):
    if (
        p.get("status") != "captured"
        or p.get("method") != "upi"
        or p.get("currency") != "INR"
        or not p.get("id")
        or p.get("captured") is not True
    ):
        return False
    with transaction() as db:
        return bool(
            db.execute(
                """UPDATE orders SET payment=? WHERE id=? AND amount=?
        AND (payment IS NULL OR payment=?) AND NOT EXISTS(SELECT 1 FROM revoked WHERE payment=?)""",
                (p["id"], p.get("order_id"), p.get("amount"), p["id"], p["id"]),
            ).rowcount
        )


def revoke(payment):
    with transaction() as db:
        db.execute("INSERT OR IGNORE INTO revoked VALUES(?)", (payment,))


VALID = "payment IS NOT NULL AND payment NOT IN (SELECT payment FROM revoked)"


def paid(code):
    with transaction() as db:
        return bool(
            db.execute(
                f"SELECT 1 FROM orders WHERE digest=? AND {VALID}", (digest(code),)
            ).fetchone()
        )


def vip_until(uid):
    with transaction() as db:
        return (
            db.execute(
                f"SELECT max(expires) FROM orders WHERE uid=? AND {VALID}", (uid,)
            ).fetchone()[0]
            or 0
        )


def redeem(uid, code):
    with transaction() as db:
        row = db.execute(
            f"SELECT * FROM orders WHERE digest=? AND {VALID}", (digest(code),)
        ).fetchone()
        if not row or row["uid"] is not None:
            return False
        if db.execute(
            f"SELECT 1 FROM orders WHERE uid=? AND expires>? AND {VALID}",
            (uid, clock()),
        ).fetchone():
            return False
        db.execute(
            "UPDATE orders SET uid=?,expires=? WHERE id=?",
            (uid, clock() + 86400 * row["days"], row["id"]),
        )
        return True
