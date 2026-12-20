import pytest

from lantern_room.notation import ParseError, parse


def test_group_flashing():
    c = parse("Fl(2) W 10s")
    assert c.rhythm == "Fl"
    assert c.groups == (2,)
    assert c.colours == ("W",)
    assert c.period == 10


def test_single_flash_defaults():
    c = parse("Fl 5s")
    assert c.groups == (1,)
    assert c.colours == ("W",)
    assert c.format() == "Fl W 5s"


def test_fixed_light():
    c = parse("F R")
    assert c.rhythm == "F"
    assert c.period is None
    assert c.format() == "F R"


def test_isophase_and_occulting():
    assert parse("Iso G 4s").format() == "Iso G 4s"
    assert parse("Oc(3) R 12s").groups == (3,)


def test_quick():
    c = parse("Q")
    assert c.period is None
    assert parse("Q(3) 10s").groups == (3,)


def test_quick_period_rules():
    with pytest.raises(ParseError):
        parse("Q(3)")
    with pytest.raises(ParseError):
        parse("VQ W 10s")


def test_morse():
    c = parse("Mo(A) W 8s")
    assert c.morse == "A"
    assert c.format() == "Mo(A) W 8s"


def test_alternating():
    c = parse("Al.WR 15s")
    assert c.colours == ("W", "R")
    assert c.format() == "Al.WR 15s"


def test_extra_spaces_and_case_of_morse():
    assert parse("  Fl (2)   W  10s ").groups == (2,)
    assert parse("Mo(k) W 6s").morse == "K"


def test_alternating_without_dot():
    assert parse("Al WR 15s") == parse("Al.WR 15s")


def test_lowercase_hint():
    with pytest.raises(ParseError, match="case sensitive"):
        parse("fl(2) w 10s")


@pytest.mark.parametrize(
    "bad",
    ["", "   ", "Xx W 5s", "Fl(0) W 5s", "Fl(x) W 5s", "Fl W", "F W 5s", "Mo W 8s", "Al W 10s", "Fl Q 5s", "Fl W 5s 6s"],
)
def test_bad_input(bad):
    with pytest.raises(ParseError):
        parse(bad)
