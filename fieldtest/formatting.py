from html import escape

from .questions import BANK, DOMAINS, PER_DOMAIN, SIZE
from .scoring import LABEL, LIMITS, RULE, SIGNATURE, USE, score_text

DISCLAIMER = (
    f"<b>How the score works</b>\n{RULE} "
    "Answer at least one question to get a score. On the Field Test scale, "
    "100 means eight correct answers. It says nothing about average intelligence.\n\n"
    f"<b>Limits of use</b>\n{LIMITS} {USE} "
    "Question selection, language, prior exposure and interruptions can affect results. "
    "For a formal assessment, consult a qualified psychologist.\n\n"
    f"<b>VIP reports</b>\n{SIGNATURE} Membership does not change scoring.\n\n"
    "See /privacy for data retention and /paysupport for membership help."
)


def duration(sec):
    minutes, seconds = divmod(max(sec, 0), 60)
    return f"{minutes:02d}:{seconds:02d}"


def question(a, now):
    i = len(a.answers)
    key, order = a.form[i]
    q = BANK[key]
    options = "\n".join(
        f"<b>{letter}</b>   {escape(q.options[idx])}"
        for letter, idx in zip("ABCD", order, strict=False)
    )
    return (
        f"<b>{DOMAINS[q.domain][0]}</b>\n"
        f"<code>{i + 1:02d} / {SIZE}    {duration(a.deadline - now)} remaining</code>\n\n"
        f"{escape(q.prompt)}\n\n{options}"
    )


def summary(a):
    rows = "\n".join(f"{DOMAINS[d][0]:<24}{v}/{PER_DOMAIN}" for d, v in a.scores.items())
    title = (
        "Time elapsed"
        if a.finished == a.deadline and len(a.answers) < SIZE
        else "Assessment complete"
    )
    return (
        f"<b>{title}</b>\n\n"
        f"<b>{LABEL}   ·   {score_text(a.correct, a.skipped)}</b>\n"
        f"<i>{LIMITS}</i>\n\n"
        f"<b>{a.correct} / {SIZE} correct</b>   ·   {a.correct / SIZE:.0%} accuracy\n"
        f"{duration(a.finished - a.started)} elapsed   ·   {a.skipped} unanswered\n"
        f"<pre>{rows}</pre>\n<b>Practice note</b>\n{a.advice}\n\n"
        f"{RULE}\n\n{USE}  /disclaimer"
    )


def review(a, i):
    key, order = a.form[i]
    q = BANK[key]
    idx = a.answers[i] if i < len(a.answers) else None
    answer = "Unanswered" if idx is None else escape(q.options[order[idx]])
    return (
        f"<b>Review   ·   {i + 1:02d} / {SIZE}</b>\n\n{escape(q.prompt)}\n\n"
        f"Your answer   ·   {answer}\n<b>Key   ·   {escape(q.options[0])}</b>\n\n{escape(q.why)}"
    )
