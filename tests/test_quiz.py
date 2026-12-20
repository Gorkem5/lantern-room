import random

import pytest

from lantern_room import quiz
from lantern_room.lights import load_lights
from lantern_room.notation import ParseError, parse
from lantern_room.timeline import build


def test_score_wrong_is_zero():
    assert quiz.score_answer("watch", False, 1, 0, 3) == 0


def test_score_fast_beats_slow():
    fast = quiz.score_answer("encode", True, 2, 0, 0)
    slow = quiz.score_answer("encode", True, 40, 0, 0)
    assert fast > slow
    assert slow == 100


def test_score_hints_cost():
    clean = quiz.score_answer("encode", True, 40, 0, 0)
    hinted = quiz.score_answer("encode", True, 40, 2, 0)
    assert hinted == 50
    assert clean > hinted


def test_score_streak_multiplier_is_capped():
    a = quiz.score_answer("decode", True, 99, 0, 5)
    b = quiz.score_answer("decode", True, 99, 0, 50)
    assert a == b == 75


def test_random_lights_are_buildable():
    rng = random.Random(1)
    for level in (1, 2, 3):
        for _ in range(200):
            c = quiz.random_light(rng, level)
            build(c)
            # round trips through the parser
            assert parse(c.format()) == c


def test_level_three_has_composites():
    rng = random.Random(4)
    lights = [quiz.random_light(rng, 3) for _ in range(600)]
    assert any(len(c.groups) > 1 for c in lights)
    assert any(c.then for c in lights)
    rng = random.Random(4)
    assert not any(len(c.groups) > 1 or c.then for c in (quiz.random_light(rng, 2) for _ in range(300)))


def test_decode_question_has_one_right_choice():
    rng = random.Random(7)
    for _ in range(50):
        q = quiz.make_question("decode", rng, 2)
        assert len(set(q.choices)) == 4
        assert q.choices[q.right_choice].startswith(("Fixed", "Alternating", "Morse", "Isophase", "Flashing", "Group", "Long", "Occulting", "Quick", "Very"))


def test_check_text_accepts_equivalent_notation():
    q = quiz.Question("encode", parse("Fl W 5s"), "x")
    assert quiz.check_text(q, "Fl(1) W 5s")
    assert quiz.check_text(q, "Fl 5s")
    assert not quiz.check_text(q, "Fl W 6s")
    with pytest.raises(ParseError):
        quiz.check_text(q, "garbage")


def test_typo_lets_you_retry():
    out = []
    rng = random.Random(5)
    peek = random.Random(5)
    peek.choice(["encode"])
    q = quiz.make_question("encode", peek, 1)
    res = quiz.run_session(
        1, kinds=["encode"], rng=rng, inp=scripted(["FL W 5s", q.answer.format()]), out=out.append, clock=lambda: 0.0
    )
    assert res.correct == 1
    assert any("can't read" in line for line in out)


def test_time_bonus_goes_through_session():
    peek = random.Random(5)
    peek.choice(["encode"])
    q = quiz.make_question("encode", peek, 1)
    ticks = iter([0.0, 3.0])
    res = quiz.run_session(
        1, kinds=["encode"], rng=random.Random(5), inp=scripted([q.answer.format()]), out=lambda s: None, clock=lambda: next(ticks)
    )
    assert res.score == 145


def scripted(answers):
    it = iter(answers)

    def inp(prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError

    return inp


def test_session_all_skipped():
    out = []
    res = quiz.run_session(3, rng=random.Random(3), inp=scripted(["skip"] * 3), out=out.append)
    assert res.asked == 3
    assert res.correct == 0
    assert res.score == 0


def test_session_perfect_run_with_cheating_inputs():
    # peek at the answers by replaying the same seed
    rng = random.Random(11)
    peek = random.Random(11)
    lights = load_lights()
    answers = []
    for _ in range(4):
        kind = peek.choice(list(quiz.KINDS))
        q = quiz.make_question(kind, peek, 1, lights)
        answers.append(str(q.right_choice + 1) if q.choices else q.answer.format())
    res = quiz.run_session(4, rng=rng, inp=scripted(answers), out=lambda s: None, clock=lambda: 0.0)
    assert res.correct == 4
    assert res.best_streak == 4
    assert res.score > 0


def test_session_eof_stops_early():
    res = quiz.run_session(5, rng=random.Random(2), inp=scripted([]), out=lambda s: None)
    assert res.asked == 0


def test_hints_are_limited():
    out = []
    res = quiz.run_session(1, kinds=["encode"], rng=random.Random(5), inp=scripted(["?", "?", "?", "skip"]), out=out.append)
    assert res.hints_used == 2
    assert any("no more hints" in line for line in out)
