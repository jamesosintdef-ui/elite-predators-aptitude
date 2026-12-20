from html import escape

from .questions import BANK, DOMAINS, PER_DOMAIN, SIZE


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
        f"<b>{title}</b>\n\n<b>{a.correct} / {SIZE} correct</b>   ·   {a.correct / SIZE:.0%} accuracy\n"
        f"{duration(a.finished - a.started)} elapsed   ·   {a.skipped} unanswered\n"
        f"<pre>{rows}</pre>\n<b>Practice note</b>\n{a.advice}\n\n"
        "<i>This score describes this sitting only. It has no IQ or percentile conversion.</i>"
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
