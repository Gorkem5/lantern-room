"""Parse chart-style light characteristics like ``Fl(2) W 10s``."""

import re
from dataclasses import dataclass

RHYTHMS = ("F", "Fl", "LFl", "Oc", "Iso", "Q", "VQ", "UQ", "Mo", "Al")

COLOURS = {
    "W": "white",
    "R": "red",
    "G": "green",
    "Y": "yellow",
    "Bu": "blue",
    "Vi": "violet",
    "Or": "orange",
}

RHYTHM_NAMES = {
    "F": "fixed",
    "Fl": "flashing",
    "LFl": "long-flashing",
    "Oc": "occulting",
    "Iso": "isophase",
    "Q": "quick flashing",
    "VQ": "very quick flashing",
    "UQ": "ultra quick flashing",
    "Mo": "morse code",
    "Al": "alternating",
}

MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.",
    "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
    "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..",
}

_COLOUR_RE = re.compile(r"W|R|G|Y|Bu|Vi|Or")


class ParseError(ValueError):
    pass


@dataclass(frozen=True)
class Characteristic:
    rhythm: str
    groups: tuple = ()
    colours: tuple = ("W",)
    period: float | None = None
    morse: str | None = None
    then: str | None = None  # Q(6)+LFl: the trailing long flash

    def format(self):
        head = self.rhythm
        if self.rhythm == "Mo":
            head += f"({self.morse})"
        elif self.groups and self.groups != (1,):
            head += "(" + "+".join(str(g) for g in self.groups) + ")"
        if self.then:
            head += "+" + self.then
        if self.rhythm == "Al":
            head += "." + "".join(self.colours)
            parts = [head]
        else:
            parts = [head, self.colours[0]]
        if self.period is not None:
            parts.append(_fmt_period(self.period))
        return " ".join(parts)

    def __str__(self):
        return self.format()


def _fmt_period(p):
    if float(p).is_integer():
        return f"{int(p)}s"
    return f"{p}s"


def _split_colours(text):
    out = []
    pos = 0
    while pos < len(text):
        m = _COLOUR_RE.match(text, pos)
        if not m:
            return None
        out.append(m.group(0))
        pos = m.end()
    return tuple(out)


def parse(text):
    """Parse a characteristic string into a Characteristic."""
    if not text or not text.strip():
        raise ParseError("empty characteristic")
    text = re.sub(r"\s+\(", "(", text.strip())
    text = re.sub(r"\s*\+\s*", "+", text)
    tokens = text.split()
    head = tokens[0]
    rest = tokens[1:]

    m = re.fullmatch(r"([A-Za-z]+)(?:\(([^)]*)\))?(?:\+([A-Za-z]+))?(?:\.([A-Za-z]+))?", head)
    if not m:
        raise ParseError(f"can't read {head!r}")
    rhythm, arg, then, al_colours = m.groups()
    if then is not None:
        if rhythm not in ("Q", "VQ", "UQ") or then != "LFl":
            raise ParseError(f"only Q(n)+LFl style lights can have a +{then} part")
    if rhythm not in RHYTHMS:
        hint = ""
        if rhythm.lower() in {r.lower() for r in RHYTHMS}:
            hint = " (rhythms are case sensitive, e.g. Fl, LFl, Iso)"
        raise ParseError(f"unknown rhythm {rhythm!r}{hint}")

    groups = ()
    morse = None
    if arg is not None:
        if rhythm == "Mo":
            morse = arg.upper()
            if morse not in MORSE:
                raise ParseError(f"no morse letter {arg!r}, use a single letter A-Z")
        elif rhythm in ("F", "Iso", "Al"):
            raise ParseError(f"{rhythm} can't have a group")
        else:
            if not re.fullmatch(r"\d+(\+\d+)*", arg):
                raise ParseError(f"bad group {arg!r}")
            groups = tuple(int(x) for x in arg.split("+"))
            if min(groups) < 1:
                raise ParseError("group must be at least 1")
            if len(groups) > 1 and rhythm not in ("Fl", "LFl", "Oc"):
                raise ParseError(f"{rhythm} can't have a composite group")
    if rhythm == "Mo" and morse is None:
        raise ParseError("Mo needs a letter, like Mo(A)")

    colours = None
    if rhythm == "Al":
        if al_colours is None:
            # allow "Al WR 15s" too
            first = _split_colours(rest[0]) if rest else None
            if first and len(first) > 1:
                al_colours = rest.pop(0)
            else:
                raise ParseError("Al needs at least two colours, like Al.WR")
        colours = _split_colours(al_colours)
        if colours is None or len(colours) < 2:
            raise ParseError(f"bad alternating colours {al_colours!r}")
    elif al_colours is not None:
        raise ParseError(f"{rhythm} can't have .{al_colours}")

    period = None
    for tok in rest:
        pm = re.fullmatch(r"(\d+(?:\.\d+)?)s?", tok)
        if pm:
            if period is not None:
                raise ParseError("two periods given")
            period = float(pm.group(1))
            continue
        cs = _split_colours(tok)
        if cs is None:
            raise ParseError(f"can't read {tok!r}")
        if len(cs) > 1:
            raise ParseError("sectored colours not supported yet")
        if colours is not None:
            raise ParseError(f"unexpected colour {tok!r}")
        colours = cs
    if colours is None:
        colours = ("W",)

    if rhythm == "F":
        if period is not None:
            raise ParseError("fixed lights have no period")
    elif rhythm in ("Q", "VQ", "UQ"):
        if groups and period is None:
            raise ParseError(f"{rhythm}({groups[0]}) needs a period, like 10s")
        if not groups and period is not None:
            raise ParseError(f"{rhythm} without a group has no period")
    elif period is None:
        raise ParseError(f"{rhythm} needs a period, like 10s")
    if period is not None and period <= 0:
        raise ParseError("period must be positive")

    if rhythm in ("Fl", "LFl", "Oc") and not groups:
        groups = (1,)

    if then and not groups:
        raise ParseError(f"{rhythm}+{then} needs a group, like {rhythm}(6)+{then}")

    return Characteristic(rhythm, groups, colours, period, morse, then)
