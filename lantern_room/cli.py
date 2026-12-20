import argparse
import sys

from .notation import ParseError, parse
from .render import describe, render_strip
from .timeline import TimelineError, build, QUICK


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


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lantern-room")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("show", help="draw a light characteristic")
    sp.add_argument("notation", help='e.g. "Fl(2) W 10s"')
    sp.set_defaults(func=cmd_show)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
