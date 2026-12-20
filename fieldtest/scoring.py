"""A transparent game scale for this form. There are no IQ norms."""

from .questions import SIZE

BASE = 60
STEP = 5
LABEL = "IQ-style practice score"
RULE = (
    f"Start at {BASE} points and add {STEP} per correct answer. "
    "Wrong, skipped and timed-out items add zero."
)
LIMITS = "This exercise has no population norms and cannot measure your IQ or percentile."
USE = "For personal practice only. Do not use for diagnosis, hiring, admissions or military selection."
SIGNATURE = (
    "A PDF signature verifies the file and issuer only. It does not certify IQ or identity."
)


def practice_score(correct: int, unanswered: int) -> int | None:
    if not 0 <= correct <= SIZE - unanswered <= SIZE:
        raise ValueError("Invalid response counts")
    return None if unanswered == SIZE else BASE + STEP * correct


def score_text(correct: int, unanswered: int) -> str:
    points = practice_score(correct, unanswered)
    return "N/A" if points is None else str(points)
