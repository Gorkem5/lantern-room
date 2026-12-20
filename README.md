# lantern-room

A terminal trainer for reading lighthouse light characteristics, the
`Fl(2) W 10s` / `Q(6)+LFl W 15s` shorthand you find on charts and in light
lists. It parses the notation, draws what the light does over one period as a
strip of characters, and quizzes you on it with points, hints and a scoreboard.

Pure Python 3.11+, no dependencies (pytest for the tests). Everything runs
offline, the light list is made up.

## Install / run

```
python -m pip install -e .          # or just run from the repo root
python -m lantern_room --help
```

Without installing you can also use `python -m lantern_room ...` from the
repository root. Installing gives you a `lantern-room` command.

## Commands

```
lantern-room show "Fl(3) G 12s"       # description + strip for one light
lantern-room quiz                      # 10 questions, all kinds, level 1
lantern-room quiz --rounds 20 --level 3 --kinds watch,identify --name ada
lantern-room scores                    # top 10
lantern-room lights                    # the bundled list of made up lights
```

`quiz` options: `--rounds N`, `--level 1|2|3`, `--kinds decode,encode,watch,identify`,
`--seed N` (repeatable sessions), `--lights FILE` (your own json list),
`--scores FILE`, `--name`, `--no-save`.

### Example

```
$ lantern-room show "Fl(2) W 10s"
Fl(2) W 10s
Group flashing (2), white, every 10 seconds

##..##..............
(# = white light, letters = coloured, . = dark, | = start of a new cycle)
```

Each character is a fixed slice of time (usually half a second), so you can
count flashes and eclipses.

## Question kinds

- **decode**: notation given, pick the right description (4 choices)
- **encode**: description given, type the notation
- **watch**: a strip is shown, type the notation
- **identify**: a strip is shown, pick which light from the list it is

Typed answers are compared by what the light *does*, not how it is spelled, so
`Fl(1) W 5s` and `Fl W 5s` are the same answer. A typo that doesn't parse lets
you try again. Type `?` for a hint (max 2, each costs 25% of the base points),
`skip` to give up.

Scoring: base 50 / 100 / 150 / 120 for decode / encode / watch / identify, up
to +50% for answering fast, -25% per hint, and a streak multiplier of +10% per
correct answer in a row (capped at +50%). Wrong answers score 0 and reset the
streak. Scores are kept in `$XDG_DATA_HOME/lantern-room/scores.json`
(`~/.local/share/...` by default).

Levels: 1 is Fl / Oc / Iso / F; 2 adds LFl, Q and Al; 3 adds VQ, Morse,
yellow lights and composite groups (`Fl(2+1)`, `Q(6)+LFl`).

## Notation

`RHYTHM[(group)] [COLOUR] [PERIOD]`

| rhythm | meaning |
|--------|---------|
| `F` | fixed |
| `Fl`, `LFl` | flashing, long-flashing (`Fl(2)`, `Fl(2+1)`) |
| `Oc` | occulting (`Oc(3)`) |
| `Iso` | isophase |
| `Q`, `VQ`, `UQ` | quick / very quick / ultra quick (`Q(3) 10s`, `Q(6)+LFl 15s`) |
| `Mo(A)` | morse letter |
| `Al.WR` | alternating colours |

Colours: `W R G Y Bu Vi Or`. Rhythm names are case sensitive.

The timings the trainer uses (flash 1s, long flash 3s, ...) are listed at the
top of `lantern_room/timeline.py`. Real lights differ, these are just
conventions so every characteristic has one picture.

## Tests

```
python -m pip install pytest
python -m pytest
```

## Known limitations

- No sectored lights (white/red/green by bearing) yet, see the open issue.
- Strips for lights whose timings don't divide evenly (e.g. `Al.WRG 20s`) are
  sampled and only approximate.
- Timings are fixed conventions, not taken from any real light list.
- One scoreboard per machine, no per-player stats.

MIT licensed.
