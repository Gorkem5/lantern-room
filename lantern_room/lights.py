"""The made-up light list that ships with the trainer."""

import json
from dataclasses import dataclass
from importlib import resources

from .notation import Characteristic, parse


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
    out = []
    for row in json.loads(text):
        out.append(
            Light(
                row["name"],
                row["region"],
                parse(row["characteristic"]),
                int(row["range_nm"]),
                int(row["height_m"]),
            )
        )
    return out
