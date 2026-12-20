"""Text views of a light: an ASCII strip and a plain english description."""

import math

from .notation import COLOURS, RHYTHM_NAMES, Characteristic
from .timeline import Timeline, build

MAX_CELLS = 80

LIT = {"W": "#", "R": "R", "G": "G", "Y": "Y", "Bu": "B", "Vi": "V", "Or": "O"}


def _seconds(p):
    return f"{p:g} second" + ("" if p == 1 else "s")


def _join(words):
    if len(words) <= 2:
        return " and ".join(words)
    return ", ".join(words[:-1]) + " and " + words[-1]


def describe(c: Characteristic) -> str:
    colour_names = [COLOURS[x] for x in c.colours]
    if c.rhythm == "F":
        return f"Fixed {colour_names[0]} light"
    if c.rhythm == "Al":
        return f"Alternating {_join(colour_names)}, every {_seconds(c.period)}"
    if c.rhythm == "Mo":
        return f"Morse code '{c.morse}', {colour_names[0]}, every {_seconds(c.period)}"
    if c.rhythm == "Iso":
        return f"Isophase {colour_names[0]}, {_seconds(c.period)} (equal light and dark)"

    name = RHYTHM_NAMES[c.rhythm]
    grouped = bool(c.groups) and c.groups != (1,)
    if grouped:
        name = "group " + name
        name = name[0].upper() + name[1:] + " (" + "+".join(str(g) for g in c.groups) + ")"
    else:
        name = name[0].upper() + name[1:]
    if c.then:
        name += " followed by a long flash"
    out = f"{name}, {colour_names[0]}"
    if c.period is not None:
        out += f", every {_seconds(c.period)}"
    return out


def _auto_res(tl: Timeline):
    marks = {0.0, tl.period}
    for s in tl.segments:
        marks.add(s.start)
        marks.add(s.end)
    g = 0
    for m in marks:
        g = math.gcd(g, int(round(m * 1000)))
    g = max(g, 50)
    # split further if the cells would be coarser than half a second
    k = math.ceil(g / 500)
    res = g / k / 1000
    if tl.period / res > MAX_CELLS:
        # boundaries don't line up nicely (Al.WRG 20s) or it's a long period of
        # quick flashes: settle for an approximate strip instead of a huge one
        res = tl.period / MAX_CELLS
    return res


def render_strip(tl: Timeline, cycles=None, res=None) -> str:
    """One char per `res` seconds, '.' for dark, '|' between cycles.

    By default enough cycles are drawn to cover about 8 seconds, so short
    periods repeat and long ones show a single cycle.
    """
    if res is None:
        res = _auto_res(tl)
    if cycles is None:
        cycles = max(1, math.ceil(8 / tl.period))
    cells = int(round(tl.period / res))
    one = []
    for i in range(cells):
        col = tl.colour_at((i + 0.5) * res)
        one.append("." if col is None else LIT[col])
    return "|".join("".join(one) for _ in range(cycles))


def strip_for(c: Characteristic, **kw) -> str:
    return render_strip(build(c), **kw)
