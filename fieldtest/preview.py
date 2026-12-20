"""Generate a portable, offline walkthrough from the public question bank."""

from base64 import b64encode
from dataclasses import asdict
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from .questions import BANK, DOMAINS, LIMIT, PER_DOMAIN
from .scoring import LABEL, LIMITS, RULE, USE, score_text

HERE = Path(__file__).parent


def image(name):
    raw = (HERE / "static" / name).read_bytes()
    return "data:image/png;base64," + b64encode(raw).decode("ascii")


if __name__ == "__main__":
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True)
    html = env.get_template("preview.html").render(
        items=[asdict(q) for q in BANK.values()],
        domains=DOMAINS,
        limit=LIMIT,
        count=PER_DOMAIN,
        points=[score_text(n, 0) for n in range(len(DOMAINS) * PER_DOMAIN + 1)],
        score_label=LABEL,
        limits=LIMITS,
        rule=RULE,
        use=USE,
        cover=image("cover.png"),
        avatar=image("avatar.png"),
    )
    Path("output").mkdir(exist_ok=True)
    Path("output/field-test.html").write_text(html, encoding="utf-8")
