# DDJ-FLX4 → FL Studio controller script

Use a **Pioneer DDJ-FLX4** as a production controller inside **FL Studio** — pads,
knobs, faders, transport, and jog wheels — **without installing rekordbox or
Serato**. This is a pure FL Studio MIDI Scripting (Python) device package.

- 16 performance pads → FPC pads on the selected channel
- Channel faders → mixer track volume
- EQ / Trim / Color knobs + crossfader → focused-plugin parameters
- Tempo faders → channel pitch
- Play / Shift+Play → play-pause toggle / record · Cue → stop · Sync → metronome · Loop → loop mode
- Jog wheels → scrub the playhead
- Play-button LED reflects playback

> **Heads up — confirm the MIDI numbers on your unit.** The control numbers were
> reconciled from the community [Mixxx DDJ-FLX4 mapping](https://github.com/mixxxdj/mixxx)
> (derived from Pioneer's official MIDI message list), **not** from a physical
> unit. The script has a built-in **log mode** to verify them in minutes — see
> [First-run verification](#first-run-verification) below.

## Requirements

- **FL Studio 20.7 or newer** (MIDI Scripting API). Python is embedded in FL —
  nothing to install.
- Windows. The FLX4 sends standard MIDI as soon as it's connected over USB —
  **no special "MIDI mode" button combo is required.** If FL Studio doesn't list
  the DDJ-FLX4 as a MIDI device at all, install Pioneer's small **DDJ-FLX4
  driver** (a separate download — you still don't need rekordbox or Serato).

## Download

**Without git:** click the green **Code** button above → **Download ZIP**, then unzip.

**With git:**

```bash
git clone https://github.com/julien-jemxai/ddj-flx4-flstudio.git
```

## Install

Copy **just the `src\DDJ-FLX4` folder** (not the whole repo) into FL Studio's
Hardware directory:

```
%USERPROFILE%\Documents\Image-Line\FL Studio\Settings\Hardware\
```

You should end up with:

```
…\Hardware\DDJ-FLX4\device_DDJFLX4.py
```

Then in FL Studio:

1. **Options → MIDI Settings.**
2. Enable the DDJ-FLX4 **input** and **output** ports.
3. Select the input and set **Controller type** to **"DDJ-FLX4"** (this script).
4. Give the input and output the **same Port number** so LED feedback works.

Full step-by-step (with a troubleshooting table) is in
[`src/DDJ-FLX4/INSTALL.md`](src/DDJ-FLX4/INSTALL.md).

## First-run verification

The control numbers should be confirmed against your physical unit:

1. Edit `device_DDJFLX4.py`, set `LOG_MIDI = True`, save.
2. In FL Studio: **View → Script output**.
3. Wiggle each control — the console prints `status / data1 / data2`.
4. **Check the pads first:** in hot-cue mode they should report **channel 7**
   (deck 1) and **channel 9** (deck 2). This is the mapping most likely to need
   a tweak.
5. Fix any mismatches in `src/DDJ-FLX4/flx4_map.py` (every control number lives
   in that one file), then reload the script by re-selecting the controller type.
6. Set `LOG_MIDI = False` when done.

## Default mapping

| Control | Action |
|---|---|
| 16 performance pads (hot-cue, deck 1 ch 7 + deck 2 ch 9) | FPC pads 1–16 on the selected channel |
| Channel faders | Volume of the selected mixer track (deck 1) and the next track (deck 2) |
| EQ Hi/Mid/Low, Trim, Color/Filter, crossfader | Parameters of the currently focused plugin |
| Tempo faders | Pitch of the selected channel |
| Play / Shift+Play | Play-pause toggle / Record |
| Cue | Stop |
| Sync | Metronome toggle |
| Loop (Reloop/Exit) | Loop mode |
| Jog wheels (side strip) | Scrub the playhead |
| Play button LED | Reflects playback state |

## Project layout

```
src/DDJ-FLX4/            # the deployable folder — copy this into FL's Hardware dir
├── device_DDJFLX4.py    # FL entry point: callbacks + MIDI dispatch
├── flx4_map.py          # all control numbers + scaling helpers (edit numbers here)
├── flx4_state.py        # shared runtime state (active deck, pad bank, shift)
├── flx4_pads.py         # pads → FPC notes
├── flx4_mixer.py        # faders / knobs / tempo → mixer & plugin params
├── flx4_transport.py    # transport buttons + jog
├── flx4_feedback.py     # LED output
└── INSTALL.md           # detailed Windows setup guide
tests/                   # 38 pytest tests (FL modules stubbed — run on any OS)
docs/superpowers/        # design spec + implementation plan
```

## Running the tests

The logic is unit-tested with the FL Studio API modules stubbed, so the suite
runs on any machine (no FL Studio, no hardware needed):

```bash
python -m venv .venv
.venv/bin/pip install pytest
.venv/bin/python -m pytest -v
```

## Known v1 gaps

- Deck-2 EQ/Trim knobs aren't mapped yet (only deck 1). Add them in `flx4_map.py`.
- Only the Play button has LED feedback. Extend in `flx4_feedback.py`.

## License

Personal project — use freely.
