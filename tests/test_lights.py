import json
import random

import pytest

from lantern_room import quiz
from lantern_room.lights import LightListError, load_lights
from lantern_room.timeline import build, same_light


def test_bundled_list_loads_and_builds():
    lights = load_lights()
    assert len(lights) >= 12
    for l in lights:
        build(l.characteristic)


def test_names_are_unique():
    names = [l.name for l in load_lights()]
    assert len(names) == len(set(names))


def test_no_two_lights_look_the_same():
    lights = load_lights()
    for i, a in enumerate(lights):
        for b in lights[i + 1 :]:
            assert not same_light(a.characteristic, b.characteristic), (a.name, b.name)


def test_load_from_path(tmp_path):
    p = tmp_path / "mine.json"
    p.write_text(json.dumps([{"name": "X", "region": "Y", "characteristic": "Fl W 5s", "range_nm": 5, "height_m": 5}]))
    (light,) = load_lights(p)
    assert light.name == "X"
    assert light.characteristic.period == 5


def _write(tmp_path, rows):
    p = tmp_path / "l.json"
    p.write_text(json.dumps(rows))
    return p


def test_bad_rows_name_the_problem(tmp_path):
    ok = {"name": "A", "region": "R", "characteristic": "Fl W 5s", "range_nm": 5, "height_m": 5}
    with pytest.raises(LightListError, match="missing field"):
        load_lights(_write(tmp_path, [{"name": "B"}]))
    with pytest.raises(LightListError, match="#2 .*Zz"):
        load_lights(_write(tmp_path, [ok, dict(ok, name="Z", characteristic="Zz W 5s")]))
    with pytest.raises(LightListError, match="duplicate"):
        load_lights(_write(tmp_path, [ok, ok]))
    with pytest.raises(LightListError, match="period"):
        load_lights(_write(tmp_path, [dict(ok, characteristic="Fl(4) W 5s")]))
    with pytest.raises(LightListError, match="bad value"):
        load_lights(_write(tmp_path, [dict(ok, range_nm="far")]))


def test_identify_needs_enough_lights(tmp_path):
    rows = [
        {"name": f"L{i}", "region": "R", "characteristic": "Fl W 5s", "range_nm": 5, "height_m": 5}
        for i in range(2)
    ]
    # same characteristic twice isn't a problem for the loader...
    lights = load_lights(_write(tmp_path, rows))
    # ...but you can't build a multiple choice from it
    with pytest.raises(ValueError, match="at least 4"):
        quiz.make_question("identify", random.Random(1), 1, lights)


def test_identify_question():
    lights = load_lights()
    rng = random.Random(9)
    for _ in range(30):
        q = quiz.make_question("identify", rng, 1, lights)
        assert len(set(q.choices)) == 4
        chosen = next(l for l in lights if l.name == q.choices[q.right_choice])
        assert chosen.characteristic == q.answer
        assert chosen.region in q.prompt
        assert q.reveal.startswith(chosen.name)
