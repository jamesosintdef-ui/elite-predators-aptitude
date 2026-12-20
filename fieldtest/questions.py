"""Original practice items. Keep identifiers and keys stable for saved attempts."""

from dataclasses import dataclass
from random import SystemRandom

DOMAINS = {
    "logic": (
        "Deduction",
        "Sketch the constraints first. Test each possible order against every rule.",
    ),
    "data": (
        "Quantitative reasoning",
        "Write down the denominator and units before comparing rates.",
    ),
    "space": (
        "Spatial reasoning",
        "Mark north and track one corner through each move.",
    ),
    "source": (
        "Evidence assessment",
        "Trace each claim to its first source. Check what the evidence actually dates.",
    ),
}
BANK = {}
PER_DOMAIN = 4
SIZE = len(DOMAINS) * PER_DOMAIN
LIMIT = 16 * 60


@dataclass(frozen=True)
class Item:
    domain: str
    tier: int
    prompt: str
    options: tuple[str, ...]
    why: str


def add(key, prompt, answers, why):
    domain, tier, _ = key.split("-")
    options = tuple(answers.split("|"))  # first is the key, randomized for delivery
    if key in BANK or len(set(options)) != 4 or len(options) != 4 or domain not in DOMAINS:
        raise ValueError(key)
    BANK[key] = Item(domain, int(tier), prompt, options, why)


def draw(rng=None):
    rng = rng or SystemRandom()
    form = []
    for level in (1, 2):
        batch = []
        for domain in DOMAINS:
            pool = [
                k for k in sorted(POOL) if BANK[k].domain == domain and BANK[k].tier == level
            ]
            for key in rng.sample(pool, PER_DOMAIN // 2):
                batch.append([key, rng.sample(range(4), 4)])
        rng.shuffle(batch)
        form.extend(batch)
    return form


add(
    "logic-1-a",
    "Every cleared brief has a source log. No unsigned brief has a source log. Which conclusion follows?",
    "All cleared briefs are signed|All signed briefs are cleared|Every log belongs to a cleared brief|Some unsigned briefs are cleared",
    "A cleared brief must have a log, which rules out an unsigned brief.",
)
add(
    "logic-1-b",
    "Four reports arrive one at a time. R follows P immediately. S arrives before P. Q arrives last. Which report is second?",
    "P|Q|R|S",
    "The only order is S, P, R, Q.",
)
add(
    "logic-1-c",
    "Exactly one of two feeds, A and B, is offline. If A is offline, the alert light is on. The light is off. What follows?",
    "B is offline|A is offline|Both feeds are live|Neither feed is live",
    "An unlit light rules out A being offline. Exactly one feed is offline.",
)
add(
    "logic-1-d",
    "Some maps are archived. Every archived item has a date. Which claim is guaranteed?",
    "Some maps have dates|All maps have dates|All dated items are maps|Some maps lack dates",
    "At least the archived maps must have dates. Nothing is known about the rest.",
)
add(
    "logic-2-a",
    "One of K, L and M wrote a note. Exactly one statement is true.\nK says “L wrote it.”\nL says “I did not write it.”\nM says “K did not write it.”\nWho wrote it?",
    "K|L|M|Cannot tell",
    "K and L contradict each other, so one is true. M must be wrong, which leaves K.",
)
add(
    "logic-2-b",
    "Five files occupy slots 1–5. C is immediately after A. B is earlier than D. E is in slot 3. D is not last. Which file is in slot 4?",
    "A|B|C|D",
    "The AC pair fits only in 1–2 or 4–5. The first placement would force D into slot 5.",
)
add(
    "logic-2-c",
    "Select exactly three of J, K, L, M and N. J requires K. K excludes L. M requires L. N excludes J. Which pair must be selected?",
    "L and N|J and K|K and N|M and K",
    "J allows only K alongside it. Without J, choosing K would exclude L and M. Only L, M and N remain.",
)
add(
    "logic-2-d",
    "A log uses this rule. If a file is public, it has a date. Four cards show one side each, with access on one side and date status on the other. Which must you flip to test the rule?",
    "Public and undated|Public and dated|Private and dated|Private and undated",
    "Only a public file without a date can violate the rule. Either exposed half of that combination needs checking.",
)
add(
    "data-1-a",
    "A desk checks 120 records. It rejects 25%, then flags one third of the rest. How many remain unflagged and accepted?",
    "60|50|75|80",
    "After 30 rejections there are 90 records. A further 30 are flagged.",
)
add(
    "data-1-b",
    "On a 1 to 50,000 map two sites are 7.6 cm apart. What is the straight-line distance?",
    "3.8 km|0.38 km|38 km|7.6 km",
    "Each centimetre represents 500 metres. Multiply 7.6 by 0.5 km.",
)
add(
    "data-1-c",
    "A camera is 7 minutes fast and set to UTC+5 hours 30 minutes. It reads 00:12 on 9 June. What is the actual UTC time?",
    "18:35 on 8 June|18:49 on 8 June|18:42 on 8 June|05:35 on 9 June",
    "Subtract 7 minutes to get 00:05 local time. Subtract 5 hours 30 minutes and cross midnight.",
)
add(
    "data-1-d",
    "A review queue grows by 20% on Monday and shrinks by 20% on Tuesday. It ends with 480 items. How many were there at the start?",
    "500|480|520|576",
    "The two multipliers give 1.2 × 0.8 = 0.96. Divide 480 by 0.96.",
)
add(
    "data-2-a",
    "Of 1,000 images, 50 are altered. A check flags 80% of altered images and 10% of genuine images. Roughly what fraction of flagged images are altered?",
    "30%|80%|42%|5%",
    "There are 40 true flags and 95 false flags. The required fraction is 40 out of 135.",
)
add(
    "data-2-b",
    "In a set of 90 reports, 55 cite A, 48 cite B and 12 cite neither. How many cite exactly one of the two?",
    "53|25|66|78",
    "78 cite at least one. The overlap is 55 + 48 − 78 = 25. Subtract 25 from 78.",
)
add(
    "data-2-c",
    "Two desks process the same batch in 6 hours and 9 hours respectively. Both start together on one batch. The faster desk stops after 2 hours. How long from the start until completion?",
    "6 hours|4 hours|5 hours|7 hours",
    "The faster desk does a third of the work. The slower desk needs six hours total for the remaining two thirds.",
)
add(
    "data-2-d",
    "An archive has 5 independent reports and 3 copies. Two are drawn uniformly without replacement. What is the probability of getting exactly one copy?",
    "15/28|3/8|9/28|15/64",
    "There are 5 × 3 matching pairs out of 8 × 7 ÷ 2 possible pairs.",
)
add(
    "space-1-a",
    "A surveyor faces southwest, turns 135° clockwise, then 90° anticlockwise. Which direction is ahead?",
    "West|East|North|Northwest",
    "The net turn is 45° clockwise from southwest, ending at west.",
)
add(
    "space-1-b",
    "A dot lies two squares east and one north of centre. Rotate the sheet 90° clockwise around the centre. Where is the dot relative to the desk?",
    "1 east, 2 south|1 west, 2 north|2 west, 1 south|2 east, 1 south",
    "East turns south and north turns east.",
)
add(
    "space-1-c",
    "On a north-up map, P is 3 km west of Q. R is 4 km south of P. Which way and how far is Q from R in a straight line?",
    "5 km northeast|7 km northeast|5 km southwest|5 km northwest",
    "From R move 4 north and 3 east. The diagonal of this right triangle is 5 km.",
)
add(
    "space-1-d",
    "An arrow points southeast. Reflect it across a vertical mirror line, then turn it 90° clockwise. Where does it point?",
    "Northwest|Northeast|Southwest|Southeast",
    "Reflection swaps east and west. Southwest turns clockwise to northwest.",
)
add(
    "space-2-a",
    "A cube has A on top, B facing you and C on the right. Roll it right once, then away from you once. Which face is now on top?",
    "B|A|C|Opposite B",
    "The right roll leaves the front unchanged. Rolling away brings that front face to the top.",
)
add(
    "space-2-b",
    "A sheet spans x = 0 to 8 and y = 0 to 8. Fold the right half left, then the top half down. Punch through at (1, 3). Which point also has a hole when unfolded?",
    "(7, 5)|(5, 7)|(7, 1)|(3, 5)",
    "Reflect across x = 4 and y = 4. The possible x values are 1 and 7, and y values are 3 and 5.",
)
add(
    "space-2-c",
    "A solid 4 × 4 × 4 cube is painted on every outside face and cut into 64 unit cubes. How many have exactly two painted faces?",
    "24|32|16|12",
    "Only non-corner cubes along edges qualify. Each of 12 edges has two.",
)
add(
    "space-2-d",
    "A marker starts at (2, −3). Positive y is north. Rotate it 90° anticlockwise about (0, 0), then reflect it across the line y = x. Where does it end?",
    "(2, 3)|(3, 2)|(−2, −3)|(−3, 2)",
    "Rotation gives (3, 2). Reflection across the diagonal swaps the coordinates.",
)
add(
    "source-1-a",
    "Six outlets report the same port closure. Five quote the sixth, which cites a single observer. How many distinct first-hand accounts are described?",
    "One|Two|Five|Six",
    "Republication adds reach. All six reports trace back to one observer.",
)
add(
    "source-1-b",
    "An archive captured a photo online on 5 May. A post claims it was first taken on 9 May of the same year. The files are identical. What can you conclude?",
    "It existed by 5 May|It was taken on 5 May|The location is false|The archive identifies the camera",
    "The archive sets a latest possible date for the image to exist. Its exact capture date is unknown.",
)
add(
    "source-1-c",
    "A claim says every ferry crossing was cancelled on Friday. Which observation alone disproves it?",
    "A verified completed Friday crossing|A Friday timetable|A ticket bought on Thursday|A ferry docked on Friday",
    "A completed crossing contradicts the universal claim. Plans and tickets do not establish movement.",
)
add(
    "source-1-d",
    "A feed contains no storm reports from 14:00 to 16:00. Its receiver was offline for that entire interval. What does this gap establish?",
    "The feed cannot resolve that interval|No storm occurred|The storm ended at 14:00|Reports were suppressed",
    "An unavailable receiver produces the same gap whether a storm occurred or not.",
)
add(
    "source-2-a",
    "A harbor looks busier in 20 new images than in 20 older ones. All new images were taken at noon and all old ones at dawn. Which comparison best isolates a change over time?",
    "Match hours and tides across both periods|Add more noon images to the new set|Count pixels instead of ships|Compare the two busiest frames",
    "Matching the observation conditions reduces the risk that daily cycles explain the difference.",
)
add(
    "source-2-b",
    "Two explanations fit missing records. A says the sensor stopped. B says the sensor worked but the network failed. The sensor always writes locally before upload. Which evidence best separates A and B?",
    "Local records during the gap|An empty remote dashboard|A second copy of the dashboard|The total gaps last year",
    "B predicts local entries during the outage. A predicts none.",
)
add(
    "source-2-c",
    "A reviewer checks only alerts marked high risk and confirms 90% of them. Which additional sample is essential to estimate the share of real incidents the system missed entirely?",
    "Random unflagged cases checked independently|Another batch of high-risk alerts|Only the confirmed incidents|A list of duplicate alerts",
    "Missed incidents lie outside the alert set. Estimating total recall also requires coverage of any other alert tiers.",
)
add(
    "source-2-d",
    "Two synchronized clocks each have an independent error bounded by ±4 minutes. One logs event A at 10:00, the other B at 10:06. Which conclusion is warranted?",
    "Either event could be earlier|A must be earlier|B must be earlier|The gap is at least two minutes",
    "A could be as late as 10:04 and B as early as 10:02. Their possible time ranges overlap.",
)


def load_private(path):
    """Use privately authored items for new tests, keeping practice keys for review."""
    import json
    from pathlib import Path

    if not path:
        return
    incoming = json.loads(Path(path).read_text(encoding="utf-8"))
    for item in incoming:
        add(**item)
    private = {item["key"] for item in incoming}
    if any(
        sum(BANK[k].domain == domain and BANK[k].tier == tier for k in private)
        < PER_DOMAIN // 2
        for domain in DOMAINS
        for tier in (1, 2)
    ):
        raise ValueError("Need at least two private items per domain and tier")
    POOL.clear()
    POOL.update(private)


POOL = set(BANK)
