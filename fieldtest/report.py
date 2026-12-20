"""Shared print and Telegram artwork, plus PDF signing."""

import math
import os
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

from reportlab.graphics.renderPDF import draw
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.svgpath import SvgPath
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from .formatting import duration
from .questions import DOMAINS, PER_DOMAIN, SIZE
from .scoring import LABEL, LIMITS, RULE, USE, score_text

INK = "#10282C"
GOLD = "#E7B46D"
PAPER = "#F9F8F2"
GREY = "#516669"
GREEN = "#177669"


def label(c, x, y, s, size=10, color=INK, font="Helvetica", right=False):
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    (c.drawRightString if right else c.drawString)(x, y, s)


def block(c, x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, y, w, h, stroke=0, fill=1)


# The two paths share the supplied 640-unit logo coordinate system.
LOGO = ElementTree.parse(Path(__file__).parent / "static" / "elite-predators.svg")
BLACK = "#000000"


def mark(c, x, y, width, *, monogram=False):
    """Place the white artwork directly in the PDF, preserving vector edges."""
    art = Drawing(640, 640)
    white = HexColor("#FFFFFF")
    for element in LOGO.findall("{http://www.w3.org/2000/svg}path"):
        lettering = element.get("id") == "wordmark"
        if lettering and monogram:
            continue
        art.add(
            SvgPath(
                element.attrib["d"],
                fillColor=None if lettering else white,
                strokeColor=white if lettering else None,
                strokeWidth=float(element.get("stroke-width", "0")),
            )
        )
    c.saveState()
    c.translate(x, y)
    scale = width / (365 if monogram else 484)
    c.scale(scale, -scale)
    draw(art, c, -328, -259.25 if monogram else -301.65)
    c.restoreState()


def contours(c, x, y):
    c.saveState()
    c.translate(x, y)
    c.setLineWidth(0.6)
    c.setStrokeColor(HexColor("#272A2B"))
    for j in range(25):
        p = c.beginPath()
        for i in range(201):
            t = i * math.pi / 100
            r = (18 + j * 6) * (
                1
                + 0.19 * math.cos(3 * t + j * 0.04)
                + 0.08 * math.sin(6 * t)
                + 0.06 * math.sin(2 * t)
            )
            (p.lineTo if i else p.moveTo)(r * math.cos(t), r * 0.81 * math.sin(t))
        c.drawPath(p)
    c.restoreState()


def banner(path):
    c = Canvas(str(path), pagesize=(600, 232))
    block(c, 0, 0, 600, 232, BLACK)
    contours(c, 477, 116)
    c.setFillColor(HexColor(BLACK))
    c.circle(477, 116, 84, stroke=0, fill=1)
    c.setStrokeColor(HexColor(GOLD))
    for deg in range(0, 360, 5):
        angle = math.radians(deg)
        d, e = math.sin(angle), math.cos(angle)
        r = 85 if deg % 45 == 0 else 90
        c.line(477 + r * d, 116 + r * e, 477 + 93 * d, 116 + 93 * e)
    mark(c, 477, 116, 139)
    label(c, 33, 184, "E L I T E   P R E D A T O R S", 13, GOLD, "Helvetica-Bold")
    label(c, 29, 99, "Field Test", 68, PAPER, "Times-Bold")
    label(c, 34, 62, "Analytical reasoning", 19, PAPER)
    block(c, 34, 31, 38, 2, GOLD)
    c.save()


def render(a, sample=False):
    pdf = BytesIO()
    c = Canvas(pdf, pagesize=A4)
    w, h = A4
    c.setTitle("Field Test | Individual performance report")
    c.setAuthor("Elite Predators")
    block(c, 0, 0, w, h, PAPER)
    block(c, 0, h - 144, w, 144, BLACK)
    c.saveState()
    clip = c.beginPath()
    clip.rect(0, h - 144, w, 144)
    c.clipPath(clip, stroke=0)
    contours(c, 510, 772)
    c.restoreState()
    c.setFillColor(HexColor(BLACK))
    c.circle(495, 770, 68, stroke=0, fill=1)
    mark(c, 495, 770, 112)
    label(
        c,
        43,
        796,
        "E L I T E   P R E D A T O R S    /    F I E L D   T E S T",
        10,
        GOLD,
        "Helvetica-Bold",
    )
    label(c, 41, 743, "Performance report", 38, PAPER, "Times-Bold")
    label(
        c,
        44,
        718,
        "SAMPLE    /    FICTIONAL SITTING" if sample else "INDIVIDUAL    /    MEMBER COPY",
        9,
        PAPER,
        "Courier-Bold",
    )
    for x, cap, value in [
        (44, "REPORT ID", a.id.upper()),
        (
            241,
            "COMPLETED  /  UTC",
            datetime.fromtimestamp(a.finished, UTC).strftime("%d %b %Y   %H:%M"),
        ),
        (462, "FORM", "EP–01  /  EN"),
    ]:
        label(c, x, 666, cap, 8, GREY, "Helvetica-Bold")
        label(c, x, 646, value, 11, INK, "Courier-Bold")
    block(c, 44, 627, w - 88, 1, "#CFD8D1")
    for x, title, value in [
        (44, LABEL, score_text(a.correct, a.skipped)),
        (182, "Correct", f"{a.correct} / {SIZE}"),
        (297, "Accuracy", f"{a.correct / SIZE:.0%}"),
        (384, "Time used", duration(a.finished - a.started)),
        (483, "Unanswered", str(a.skipped)),
    ]:
        label(c, x, 574, value, 26, GREEN if x == 44 else INK, "Helvetica-Bold")
        label(c, x, 552, title, 10, GREY)
    block(c, 44, 530, w - 88, 1, "#CFD8D1")
    label(c, 44, 491, "Section breakdown", 22, INK, "Times-Bold")
    label(c, w - 44, 491, "CORRECT", 8, GREY, "Helvetica-Bold", True)
    for i, (domain, n) in enumerate(a.scores.items()):
        y = 454 - i * 36
        label(c, 44, y, DOMAINS[domain][0], 12)
        for j in range(PER_DOMAIN):
            block(c, 247 + j * 58, y, 54, 9, GREEN if j < n else "#DBE3DD")
        label(c, w - 44, y, f"{n} / {PER_DOMAIN}", 12, INK, "Courier-Bold", True)
    block(c, 44, 228, w - 88, 83, "#EAF0EA")
    block(c, 44, 228, 3, 83, GREEN)
    label(c, 60, 286, "PRACTICE NOTE", 9, GREEN, "Helvetica-Bold")
    from reportlab.lib.utils import simpleSplit

    for i, line in enumerate(simpleSplit(a.advice, "Helvetica", 12, w - 125)):
        label(c, 60, 263 - 16 * i, line, 12)
    label(c, 44, 198, "Scoring and limits of use", 15, INK, "Times-Bold")
    for i, line in enumerate(
        (
            RULE,
            "A score of 100 means eight correct answers. Answer at least one question to get a score.",
            LIMITS,
            USE,
        )
    ):
        label(c, 44, 178 - i * 15, line, 10, GREY)
    block(c, 44, 114, w - 88, 1, "#CFD8D1")
    label(c, 44, 86, "Digitally signed   /   Elite Predators", 12, INK, "Helvetica-Bold")
    label(
        c,
        44,
        66,
        "Inspect the signature in a PDF reader to check the issuer and file integrity.",
        10,
        GREY,
    )
    label(
        c,
        44,
        46,
        "The signature authenticates this record. Participant identity was not verified.",
        9,
        GREY,
    )
    label(c, w - 44, 86, "01  /  01", 10, GREEN, "Courier-Bold", True)
    c.save()
    return pdf.getvalue()


def load_signer():
    from pyhanko.sign import signers

    signer = signers.SimpleSigner.load_pkcs12(
        os.environ["SIGNING_P12"], passphrase=os.environ["SIGNING_PASSWORD"].encode()
    )
    if not signer:
        raise ValueError("Cannot load signing certificate")
    expiry = signer.signing_cert["tbs_certificate"]["validity"]
    if not expiry["not_before"].native <= datetime.now(UTC) < expiry["not_after"].native:
        raise ValueError("Signing certificate outside validity period")
    return signer


def signed(a, signer=None, sample=False):
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
    from pyhanko.sign import signers

    meta = signers.PdfSignatureMetadata(
        field_name="ElitePredators", reason="Field Test result", md_algorithm="sha256"
    )
    doc = IncrementalPdfFileWriter(BytesIO(render(a, sample)))
    return signers.sign_pdf(doc, meta, signer=signer or load_signer()).getvalue()


def avatar(path):
    c = Canvas(str(path), pagesize=(400, 400))
    block(c, 0, 0, 400, 400, BLACK)
    mark(c, 200, 200, 298, monogram=True)
    c.save()
