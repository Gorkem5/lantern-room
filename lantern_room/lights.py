"""The made-up light list that ships with the trainer."""

import json
from dataclasses import dataclass
from importlib import resources

from .notation import Characteristic, ParseError, parse
from .timeline import TimelineError, build


class LightListError(ValueError):
    pass


@dataclass(frozen=True)
class Light:
    name: str
    region: str
    characteristic: Characteristic
    range_nm: int
    height_m: int

    def summary(self):
        return f"{self.name} ({self.region}): {self.characteristic.format()}, {self.range_nm} nm, {self.height_m} m"


def load_lights(path=None):
    if path is None:
        text = resources.files("lantern_room").joinpath("data/lights.json").read_text(encoding="utf-8")
    else:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    try:
        rows = json.loads(text)
    except json.JSONDecodeError as e:
        raise LightListError(f"not valid json: {e}") from e
    if not isinstance(rows, list):
        raise LightListError("expected a list of lights")

    out = []
    seen = set()
    for i, row in enumerate(rows, 1):
        try:
            name = row["name"]
            if name in seen:
                raise LightListError(f"light #{i}: duplicate name {name!r}")
            seen.add(name)
            c = parse(row["characteristic"])
            build(c)
            light = Light(name, row["region"], c, int(row["range_nm"]), int(row["height_m"]))
        except KeyError as e:
            raise LightListError(f"light #{i}: missing field {e}") from e
        except (ParseError, TimelineError) as e:
            raise LightListError(f"light #{i} ({row.get('name')}): {e}") from e
        except (TypeError, ValueError) as e:
            if isinstance(e, LightListError):
                raise
            raise LightListError(f"light #{i}: bad value ({e})") from e
        out.append(light)
    return out
