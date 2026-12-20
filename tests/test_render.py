from lantern_room.cli import main
from lantern_room.notation import parse
from lantern_room.render import describe, render_strip, strip_for
from lantern_room.timeline import build


def test_strip_group_flash():
    s = strip_for(parse("Fl(2) W 10s"), cycles=1, res=0.5)
    assert s == "##..##" + "." * 14


def test_strip_cycles_marker():
    s = strip_for(parse("Fl W 5s"), cycles=2, res=1)
    assert s == "#....|#...."


def test_strip_coloured():
    s = strip_for(parse("Oc R 4s"), cycles=1, res=1)
    assert s == ".RRR"


def test_default_cycles_cover_about_eight_seconds():
    assert strip_for(parse("Fl W 5s")).count("|") == 1
    assert strip_for(parse("Fl W 10s")).count("|") == 0


def test_strip_quick_gets_fine_resolution():
    s = render_strip(build(parse("Q W")), cycles=1)
    assert s.count("#") == 3
    assert len(s) == 10


def test_describe():
    assert describe(parse("Fl(2) W 10s")) == "Group flashing (2), white, every 10 seconds"
    assert describe(parse("Fl R 5s")) == "Flashing, red, every 5 seconds"
    assert describe(parse("Al.WRG 12s")) == "Alternating white, red and green, every 12 seconds"
    assert describe(parse("F G")) == "Fixed green light"
    assert describe(parse("Al.WR 15s")) == "Alternating white and red, every 15 seconds"
    assert describe(parse("Mo(A) W 8s")) == "Morse code 'A', white, every 8 seconds"
    assert describe(parse("Iso G 4s")).startswith("Isophase green, 4 seconds")
    assert describe(parse("Q W")) == "Quick flashing, white"
    assert describe(parse("Fl(2+1) W 15s")) == "Group flashing (2+1), white, every 15 seconds"
    assert describe(parse("Q(6)+LFl W 15s")) == "Group quick flashing (6) followed by a long flash, white, every 15 seconds"


def test_show_command(capsys):
    assert main(["show", "Fl(2) W 10s"]) == 0
    out = capsys.readouterr().out
    assert "Fl(2) W 10s" in out
    assert "##..##" in out


def test_show_bad_input(capsys):
    assert main(["show", "Zz 3s"]) == 2
    assert "error" in capsys.readouterr().err
