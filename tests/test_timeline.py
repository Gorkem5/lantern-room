import pytest

from lantern_room.notation import parse
from lantern_room.timeline import TimelineError, build, same_light


def spans(text):
    tl = build(parse(text))
    return [(s.start, s.end) for s in tl.segments]


def test_single_flash():
    tl = build(parse("Fl W 5s"))
    assert tl.period == 5
    assert spans("Fl W 5s") == [(0.0, 1.0)]


def test_group_flash():
    assert spans("Fl(2) W 10s") == [(0.0, 1.0), (2.0, 3.0)]


def test_long_flash():
    assert spans("LFl W 10s") == [(0.0, 3.0)]


def test_occulting():
    assert spans("Oc W 4s") == [(1.0, 4.0)]
    assert spans("Oc(2) W 8s") == [(1.0, 2.0), (3.0, 8.0)]


def test_isophase():
    assert spans("Iso G 4s") == [(0.0, 2.0)]


def test_quick_continuous():
    tl = build(parse("Q W"))
    assert tl.period == 1.0
    assert spans("Q W") == [(0.0, 0.3)]


def test_quick_group():
    s = spans("Q(3) W 10s")
    assert len(s) == 3
    assert s[1] == (1.0, 1.3)


def test_morse_a():
    assert spans("Mo(A) W 8s") == [(0.0, 0.5), (1.0, 2.5)]


def test_morse_other_letters():
    assert spans("Mo(U) W 8s") == [(0.0, 0.5), (1.0, 1.5), (2.0, 3.5)]
    assert spans("Mo(E) W 4s") == [(0.0, 0.5)]
    assert spans("Mo(T) W 4s") == [(0.0, 1.5)]


def test_every_morse_letter_builds_in_ten_seconds():
    import string

    for ch in string.ascii_uppercase:
        build(parse(f"Mo({ch}) W 10s"))


def test_alternating_colours():
    tl = build(parse("Al.WR 10s"))
    assert [(s.start, s.end, s.colour) for s in tl.segments] == [(0.0, 5.0, "W"), (5.0, 10.0, "R")]


def test_colour_at():
    tl = build(parse("Fl(2) R 10s"))
    assert tl.colour_at(0.5) == "R"
    assert tl.colour_at(1.5) is None
    assert tl.colour_at(10.5) == "R"


def test_fixed():
    assert build(parse("F R")).lit_time() == 1.0


def test_same_light_ignores_spelling():
    assert same_light(parse("Fl W 5s"), parse("Fl(1) W 5s"))
    assert not same_light(parse("Fl W 5s"), parse("Fl W 6s"))
    assert not same_light(parse("Fl W 5s"), parse("Fl R 5s"))


def test_does_not_fit():
    with pytest.raises(TimelineError):
        build(parse("Fl(4) W 5s"))
    with pytest.raises(TimelineError):
        build(parse("Fl W 1s"))
    with pytest.raises(TimelineError):
        build(parse("Oc(3) W 4s"))


def test_composite_flash():
    assert spans("Fl(2+1) W 15s") == [(0.0, 1.0), (2.0, 3.0), (5.0, 6.0)]


def test_composite_occulting():
    assert spans("Oc(2+1) W 12s") == [(1.0, 2.0), (3.0, 5.0), (6.0, 12.0)]


def test_quick_plus_long_flash():
    s = spans("Q(6)+LFl W 15s")
    assert len(s) == 7
    assert s[5] == (5.0, 5.3)
    assert s[6] == (7.0, 10.0)


def test_composite_too_long():
    with pytest.raises(TimelineError):
        build(parse("Q(9)+LFl W 10s"))


def test_long_flash_group():
    assert spans("LFl(2) W 20s") == [(0.0, 3.0), (4.0, 7.0)]
