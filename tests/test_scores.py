from datetime import datetime

from lantern_room import cli, scores


def entry(score, name="me"):
    return {"name": name, "score": score, "correct": 5, "asked": 10, "level": 1}


def test_missing_file_is_empty(tmp_path):
    assert scores.load_scores(tmp_path / "nope.json") == []


def test_add_and_rank(tmp_path):
    p = tmp_path / "s.json"
    assert scores.add_score(entry(100), p) == 1
    assert scores.add_score(entry(300), p) == 1
    assert scores.add_score(entry(200), p) == 2
    assert [e["score"] for e in scores.load_scores(p)] == [300, 200, 100]


def test_only_top_ten_kept(tmp_path):
    p = tmp_path / "s.json"
    for i in range(12):
        scores.add_score(entry(100 + i), p)
    kept = scores.load_scores(p)
    assert len(kept) == 10
    assert min(e["score"] for e in kept) == 102
    assert scores.add_score(entry(1), p) is None


def test_corrupt_file_is_backed_up(tmp_path, capsys):
    p = tmp_path / "s.json"
    p.write_text("{not json")
    assert scores.add_score(entry(5), p) == 1
    assert (tmp_path / "s.json.bak").read_text() == "{not json"
    assert len(scores.load_scores(p)) == 1
    assert "unreadable" in capsys.readouterr().err


def test_wrong_shape_is_backed_up(tmp_path):
    p = tmp_path / "s.json"
    p.write_text("{}")
    assert scores.load_scores(p) == []
    assert (tmp_path / "s.json.bak").exists()


def test_no_tmp_file_left_behind(tmp_path):
    p = tmp_path / "s.json"
    scores.add_score(entry(5), p)
    assert [x.name for x in tmp_path.iterdir()] == ["s.json"]


def test_creates_parent_dir(tmp_path):
    p = tmp_path / "a" / "b" / "s.json"
    scores.add_score(entry(10), p, when=datetime(2026, 1, 2, 3, 4))
    assert scores.load_scores(p)[0]["date"] == "2026-01-02 03:04"


def test_format():
    assert scores.format_scores([]) == "no scores yet"
    text = scores.format_scores([dict(entry(250, "ada"), date="2026-01-01 10:00")])
    assert "250" in text and "ada" in text and "5/10" in text


def test_scores_command(tmp_path, capsys):
    p = tmp_path / "s.json"
    scores.add_score(entry(42, "bob"), p)
    assert cli.main(["scores", "--scores", str(p)]) == 0
    assert "bob" in capsys.readouterr().out


def test_quiz_saves_score(tmp_path, monkeypatch, capsys):
    p = tmp_path / "s.json"
    monkeypatch.setattr("builtins.input", lambda prompt="": "skip")
    assert cli.main(["quiz", "--rounds", "2", "--seed", "1", "--scores", str(p), "--name", "tester"]) == 0
    saved = scores.load_scores(p)
    assert saved[0]["name"] == "tester"
    assert saved[0]["asked"] == 2


def test_quiz_no_save(tmp_path, monkeypatch):
    p = tmp_path / "s.json"
    monkeypatch.setattr("builtins.input", lambda prompt="": "skip")
    cli.main(["quiz", "--rounds", "1", "--seed", "1", "--scores", str(p), "--no-save"])
    assert not p.exists()
