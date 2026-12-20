import argparse
import random
import sys

from . import quiz, scores
from .lights import LightListError, load_lights
from .notation import ParseError, parse
from .render import describe, render_strip
from .timeline import TimelineError, build


def cmd_show(args):
    try:
        c = parse(args.notation)
        tl = build(c)
    except (ParseError, TimelineError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(c.format())
    print(describe(c))
    print()
    print(render_strip(tl))
    print("(# = white light, letters = coloured, . = dark, | = start of a new cycle)")
    return 0


def cmd_quiz(args):
    kinds = [k.strip() for k in args.kinds.split(",") if k.strip()]
    bad = [k for k in kinds if k not in quiz.KINDS]
    if bad or not kinds:
        print(f"error: unknown question kind(s): {', '.join(bad) or '(none)'}", file=sys.stderr)
        return 2
    rng = random.Random(args.seed)
    try:
        lights = load_lights(args.lights)
    except (OSError, LightListError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print("Type your answer, ? for a hint (costs points), skip to give up.")
    try:
        res = quiz.run_session(args.rounds, kinds, args.level, rng, lights=lights)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print()
    print(f"Score: {res.score}   correct: {res.correct}/{res.asked}   best streak: {res.best_streak}")
    if res.asked and not args.no_save:
        entry = {
            "name": args.name,
            "score": res.score,
            "correct": res.correct,
            "asked": res.asked,
            "level": args.level,
        }
        rank = scores.add_score(entry, args.scores)
        if rank:
            print(f"That's #{rank} on the scoreboard.")
    return 0


def cmd_scores(args):
    print(scores.format_scores(scores.load_scores(args.scores)))
    return 0


def cmd_lights(args):
    try:
        lights = load_lights(args.file)
    except (OSError, LightListError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    for l in lights:
        print(l.summary())
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lantern-room")
    sub = ap.add_subparsers(dest="cmd", required=True)

    qp = sub.add_parser("quiz", help="practice session")
    qp.add_argument("--rounds", type=int, default=10)
    qp.add_argument("--kinds", default=",".join(quiz.KINDS))
    qp.add_argument("--level", type=int, choices=[1, 2, 3], default=1)
    qp.add_argument("--seed", type=int, default=None)
    qp.add_argument("--lights", help="json light list for identify questions (default: bundled list)")
    qp.add_argument("--name", default="anon", help="name for the scoreboard")
    qp.add_argument("--scores", help="scoreboard file (default: under XDG data dir)")
    qp.add_argument("--no-save", action="store_true", help="don't record this run")
    qp.set_defaults(func=cmd_quiz)

    scp = sub.add_parser("scores", help="show the scoreboard")
    scp.add_argument("--scores", help="scoreboard file")
    scp.set_defaults(func=cmd_scores)

    lp = sub.add_parser("lights", help="list the bundled (made up) lights")
    lp.add_argument("--file", help="use your own json list instead")
    lp.set_defaults(func=cmd_lights)

    sp = sub.add_parser("show", help="draw a light characteristic")
    sp.add_argument("notation", help='e.g. "Fl(2) W 10s"')
    sp.set_defaults(func=cmd_show)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
