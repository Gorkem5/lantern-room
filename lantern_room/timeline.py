"""Turn a Characteristic into lit segments over one period.

Conventions (real lights vary, these are just what the trainer uses):
  Fl    flash 1s, 1s dark between flashes in a group
  LFl   flash 3s, 1s dark between flashes
  Oc    1s eclipses, 1s light between eclipses in a group
  Q     0.3s on / 0.7s off      (60/min)
  VQ    0.2s on / 0.3s off      (120/min)
  UQ    0.1s on / 0.1s off
  Mo    dot 0.5s, dash 1.5s, 0.5s between elements
  Iso   half the period lit, half dark
  Al    each colour gets an equal share of the period
  F     one segment, period reported as 1s
"""

from dataclasses import dataclass

from .notation import MORSE, Characteristic

FLASH = 1.0
LONG_FLASH = 3.0
GAP = 1.0
ECLIPSE = 1.0
QUICK = {"Q": (0.3, 0.7), "VQ": (0.2, 0.3), "UQ": (0.1, 0.1)}
DOT = 0.5
DASH = 1.5


class TimelineError(ValueError):
    pass


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    colour: str


@dataclass(frozen=True)
class Timeline:
    period: float
    segments: tuple

    def colour_at(self, t):
        t = t % self.period
        for s in self.segments:
            if s.start <= t < s.end:
                return s.colour
        return None

    def lit_time(self):
        return round(sum(s.end - s.start for s in self.segments), 3)


def _segments_from_events(events, colour_for, period):
    """events: list of (duration, lit). Anything left over is dark."""
    t = 0.0
    out = []
    for dur, lit in events:
        if lit:
            out.append(Segment(round(t, 3), round(t + dur, 3), colour_for))
        t += dur
    if t > period + 1e-9:
        raise TimelineError(f"pattern takes {t:g}s but the period is only {period:g}s")
    return out, t


def _flashes(on, gap, groups):
    ev = []
    for gi, n in enumerate(groups):
        if gi > 0:
            ev.append((gap * 2, False))
        for i in range(n):
            if i > 0:
                ev.append((gap, False))
            ev.append((on, True))
    return ev


def build(c: Characteristic) -> Timeline:
    colour = c.colours[0]
    if c.rhythm == "F":
        return Timeline(1.0, (Segment(0.0, 1.0, colour),))

    if c.rhythm == "Al":
        step = c.period / len(c.colours)
        segs = tuple(
            Segment(round(i * step, 3), round((i + 1) * step, 3), col)
            for i, col in enumerate(c.colours)
        )
        return Timeline(c.period, segs)

    if c.rhythm == "Iso":
        half = c.period / 2
        return Timeline(c.period, (Segment(0.0, round(half, 3), colour),))

    if c.rhythm in QUICK:
        on, off = QUICK[c.rhythm]
        if not c.groups:
            return Timeline(round(on + off, 3), (Segment(0.0, on, colour),))
        if c.period is None:
            raise TimelineError("grouped quick flashing needs a period")
        events = []
        for i in range(c.groups[0]):
            events.append((on, True))
            events.append((off, False))
        segs, used = _segments_from_events(events, colour, c.period)
        if used >= c.period - 1e-9:
            raise TimelineError("no dark interval left in the period")
        return Timeline(c.period, tuple(segs))

    if c.rhythm == "Mo":
        events = []
        for i, ch in enumerate(MORSE[c.morse]):
            if i > 0:
                events.append((DOT, False))
            events.append((DOT if ch == "." else DASH, True))
        segs, used = _segments_from_events(events, colour, c.period)
        if used >= c.period - 1e-9:
            raise TimelineError("no dark interval left in the period")
        return Timeline(c.period, tuple(segs))

    if c.rhythm in ("Fl", "LFl"):
        on = FLASH if c.rhythm == "Fl" else LONG_FLASH
        events = _flashes(on, GAP, c.groups)
        segs, used = _segments_from_events(events, colour, c.period)
        if used >= c.period - 1e-9:
            raise TimelineError("no dark interval left in the period")
        return Timeline(c.period, tuple(segs))

    if c.rhythm == "Oc":
        events = []
        for gi, n in enumerate(c.groups):
            for i in range(n):
                events.append((ECLIPSE, False))
                if i < n - 1:
                    events.append((ECLIPSE, True))
        _, used = _segments_from_events(events, colour, c.period)
        if used >= c.period - 1e-9:
            raise TimelineError("no light left in the period")
        events.append((c.period - used, True))
        segs, _ = _segments_from_events(events, colour, c.period)
        return Timeline(c.period, tuple(segs))

    raise TimelineError(f"don't know how to build {c.rhythm}")


def same_light(a: Characteristic, b: Characteristic) -> bool:
    """True if both show exactly the same thing."""
    return build(a) == build(b)
