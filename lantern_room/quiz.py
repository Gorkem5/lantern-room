"""Question generation, answer checking and scoring."""

import random
import time
from dataclasses import dataclass, field

from .lights import load_lights
from .notation import COLOURS, Characteristic, ParseError, parse
from .render import describe, strip_for
from .timeline import TimelineError, build, same_light

KINDS = ("decode", "encode", "watch", "identify")
BASE = {"decode": 50, "encode": 100, "watch": 150, "identify": 120}
TIME_LIMIT = {"decode": 15, "encode": 30, "watch": 30, "identify": 25}
HINT_COST = 0.25
MAX_HINTS = 2
STREAK_STEP = 0.1
STREAK_CAP = 5

PERIODS = [4, 5, 6, 8, 10, 12, 15, 20, 30]

# what each difficulty level can draw from
LEVELS = {
    1: ["Fl", "Oc", "Iso", "F"],
    2: ["Fl", "Oc", "Iso", "F", "LFl", "Q", "Al"],
    3: ["Fl", "Oc", "Iso", "F", "LFl", "Q", "VQ", "Al", "Mo"],
}


GROUP_SIZES = {1: [1, 1, 2], 2: [1, 2, 3], 3: [1, 2, 3, 4]}


def score_answer(kind, correct, elapsed, hints, streak):
    """streak is the number of correct answers in a row *before* this one."""
    if not correct:
        return 0
    base = BASE[kind]
    bonus = base * 0.5 * max(0.0, 1 - elapsed / TIME_LIMIT[kind])
    pts = base + bonus - base * HINT_COST * hints
    mult = 1 + STREAK_STEP * min(streak, STREAK_CAP)
    return round(max(pts, 0) * mult)


def random_light(rng, level=1):
    pool = LEVELS[level]
    while True:
        rhythm = rng.choice(pool)
        colours = ("W",)
        if rhythm != "Al":
            colours = (rng.choice(["W", "W", "R", "G"] + (["Y"] if level > 2 else [])),)
        groups = ()
        period = None
        morse = None
        then = None
        if rhythm in ("Fl", "LFl", "Oc"):
            groups = (rng.choice(GROUP_SIZES[level]),)
            period = rng.choice(PERIODS)
            if level == 3 and rhythm in ("Fl", "Oc") and rng.random() < 0.3:
                groups = rng.choice([(2, 1), (3, 1), (2, 2)])
        elif rhythm == "Iso":
            period = rng.choice([2, 4, 6, 8])
        elif rhythm in ("Q", "VQ"):
            if rng.random() < 0.5:
                groups = (rng.choice([3, 6, 9]),)
                period = rng.choice([10, 15, 20])
                if level == 3 and rhythm == "Q" and groups[0] in (6, 9) and rng.random() < 0.5:
                    then = "LFl"
        elif rhythm == "Al":
            colours = rng.choice([("W", "R"), ("W", "G"), ("R", "G"), ("W", "R", "G")])
            period = rng.choice([10, 12, 15, 20])
        elif rhythm == "Mo":
            morse = rng.choice(["A", "B", "D", "K", "U"])
            period = rng.choice([8, 10, 15, 20])
        c = Characteristic(rhythm, groups, colours, period, morse, then)
        try:
            build(c)
        except TimelineError:
            continue
        return c


def _variant(c, rng, level):
    """Something close to c but not the same light."""
    for _ in range(50):
        pick = rng.random()
        if pick < 0.4 and c.groups and c.rhythm != "Q":
            g = max(1, c.groups[0] + rng.choice([-1, 1]))
            v = Characteristic(c.rhythm, (g,), c.colours, c.period, c.morse)
        elif pick < 0.7 and c.period:
            v = Characteristic(c.rhythm, c.groups, c.colours, c.period + rng.choice([-2, 2, 5]), c.morse)
        elif pick < 0.85 and c.rhythm != "Al":
            col = rng.choice([x for x in ("W", "R", "G") if x != c.colours[0]])
            v = Characteristic(c.rhythm, c.groups, (col,), c.period, c.morse)
        else:
            v = random_light(rng, level)
        try:
            if v.period is not None and v.period <= 0:
                continue
            if not same_light(v, c):
                return v
        except TimelineError:
            continue
    return random_light(rng, level)


@dataclass
class Question:
    kind: str
    answer: Characteristic
    prompt: str
    choices: list = field(default_factory=list)  # decode only, descriptions
    right_choice: int = 0
    reveal: str = ""  # extra line shown after answering

    def hint(self, n):
        a = self.answer
        if n == 1:
            return f"the rhythm is {a.rhythm}"
        parts = []
        if a.groups:
            parts.append("group of " + "+".join(map(str, a.groups)))
        if a.then:
            parts.append("ends with a long flash")
        if a.period:
            parts.append(f"period {a.period:g}s")
        parts.append("colour " + "/".join(COLOURS[x] for x in a.colours))
        return ", ".join(parts)


def _identify_question(rng, lights):
    """Pick a light from the list and three others that look different."""
    target = rng.choice(lights)
    others = [l for l in lights if l is not target and not same_light(l.characteristic, target.characteristic)]
    if len(others) < 3:
        raise ValueError("identify questions need at least 4 lights that look different from each other")
    picks = rng.sample(others, 3) + [target]
    rng.shuffle(picks)
    prompt = (
        f"Night watch. Somewhere off {target.region} you pick up this light:\n\n  "
        + strip_for(target.characteristic)
        + "\n\nWhich one is it?"
    )
    return Question(
        "identify",
        target.characteristic,
        prompt,
        [l.name for l in picks],
        picks.index(target),
        reveal=target.summary(),
    )


def make_question(kind, rng, level=1, lights=None):
    if kind == "identify":
        if not lights:
            raise ValueError("identify questions need a light list")
        return _identify_question(rng, lights)
    c = random_light(rng, level)
    if kind == "decode":
        options = [describe(c)]
        while len(options) < 4:
            d = describe(_variant(c, rng, level))
            if d not in options:
                options.append(d)
        rng.shuffle(options)
        q = Question(kind, c, f"What does  {c.format()}  mean?", options, options.index(describe(c)))
        return q
    if kind == "encode":
        return Question(kind, c, f"Write the notation for:  {describe(c)}")
    if kind == "watch":
        return Question(kind, c, "Which light is this?\n\n  " + strip_for(c) + "\n")
    raise ValueError(kind)


def check_text(q, text):
    """True if text shows the same light as the answer.

    Raises ParseError / TimelineError if text isn't a valid light at all, so
    the caller can let the player try again instead of marking it wrong.
    """
    return same_light(parse(text), q.answer)


@dataclass
class Result:
    score: int = 0
    asked: int = 0
    correct: int = 0
    best_streak: int = 0
    hints_used: int = 0


def run_session(rounds, kinds=KINDS, level=1, rng=None, inp=None, out=print, clock=time.monotonic, lights=None):
    rng = rng or random.Random()
    inp = inp or input
    if lights is None and "identify" in kinds:
        lights = load_lights()
    res = Result()
    streak = 0
    for n in range(1, rounds + 1):
        kind = rng.choice(list(kinds))
        q = make_question(kind, rng, level, lights)
        out(f"\n--- Question {n}/{rounds} ({kind}) ---")
        out(q.prompt)
        if q.choices:
            for i, ch in enumerate(q.choices, 1):
                out(f"  {i}) {ch}")
        started = clock()
        hints = 0
        ok = None
        eliminated = set()
        while ok is None:
            try:
                raw = inp("> ").strip()
            except EOFError:
                out("\n(input closed)")
                return res
            if raw == "?":
                if hints >= MAX_HINTS:
                    out("no more hints")
                    continue
                hints += 1
                if q.choices:
                    # decode questions don't use Question.hint(): a hint
                    # crosses out one wrong answer instead
                    wrong =[i for i in range(4) if i != q.right_choice and i not in eliminated]
                    gone = wrong[0]
                    eliminated.add(gone)
                    out(f"  it's not {gone + 1}")
                else:
                    out("  hint: " + q.hint(hints))
                continue
            if raw.lower() in ("skip", "s"):
                ok = False
            elif q.choices:
                if raw.isdigit() and 1 <= int(raw) <= 4:
                    ok = int(raw) - 1 == q.right_choice
                else:
                    out("pick 1-4, ? for a hint or skip")
                    continue
            else:
                try:
                    ok = check_text(q, raw)
                except (ParseError, TimelineError) as e:
                    out(f"  can't read that ({e}), try again")
        elapsed = clock() - started
        pts = score_answer(kind, ok, elapsed, hints, streak)
        res.asked += 1
        res.hints_used += hints
        if ok:
            res.correct += 1
            streak += 1
            res.best_streak = max(res.best_streak, streak)
            out(f"correct! +{pts}  (streak {streak})")
        else:
            streak = 0
            out(f"no. it was {q.answer.format()}  ({describe(q.answer)})")
        if q.reveal:
            out(f"  {q.reveal}")
        res.score += pts
    return res
