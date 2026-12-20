"""Top-10 scoreboard kept in a small json file."""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

KEEP = 10


def default_path():
    base = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return Path(base) / "lantern-room" / "scores.json"


def load_scores(path=None):
    path = Path(path) if path else default_path()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        data = None
    if not _looks_ok(data):
        # don't silently throw the old file away, the next save would overwrite it
        backup = path.with_name(path.name + ".bak")
        os.replace(path, backup)
        print(f"warning: {path} was unreadable, moved to {backup}", file=sys.stderr)
        return []
    return data


def _looks_ok(data):
    return isinstance(data, list) and all(
        isinstance(e, dict) and {"name", "score", "correct", "asked", "level", "date"} <= e.keys() for e in data
    )


def add_score(entry, path=None, when=None):
    """Insert a result, return its 1-based rank or None if it didn't make the top 10."""
    path = Path(path) if path else default_path()
    entry = dict(entry)
    entry["date"] = (when or datetime.now()).strftime("%Y-%m-%d %H:%M")
    scores = load_scores(path)
    scores.append(entry)
    # stable sort: older runs win ties
    scores.sort(key=lambda e: -e["score"])
    scores = scores[:KEEP]
    rank = None
    for i, e in enumerate(scores, 1):
        if e is entry:  # identity on purpose: equal scores are different runs
            rank = i
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(scores, f, indent=2)
    os.replace(tmp, path)
    return rank


def format_scores(scores):
    if not scores:
        return "no scores yet"
    lines = [f"{'#':>2}  {'score':>5}  {'right':>7}  {'lvl':>3}  {'name':<12}  date"]
    for i, e in enumerate(scores, 1):
        right = f"{e['correct']}/{e['asked']}"
        lines.append(f"{i:>2}  {e['score']:>5}  {right:>7}  {e['level']:>3}  {e['name']:<12}  {e['date']}")
    return "\n".join(lines)
