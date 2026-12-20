import json
import random

from lantern_room import quiz
from lantern_room.lights import load_lights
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
