# Jog Wheels for Studio Mixing — Design

**Date:** 2026-06-11
**Status:** Approved design, pre-implementation
**Branch:** feat/jog-mixing

## Goal

Repurpose the DDJ-FLX4's two jog wheels for FL Studio studio production:
- **Left wheel (deck 1):** scrub/seek the song playhead to locate spots in
  recorded vocals/instruments and line up samples.
- **Right wheel (deck 2):** ride the volume of the currently-selected mixer
  track, with Shift to switch which track is selected.

## Key research findings (drive this design)

Source: Mixxx `Pioneer-DDJ-FLX4.midi.xml` + script, and the FL Studio MIDI
Scripting API stubs (IL-Group/FL-Studio-API-Stubs).

1. **Jog decode is offset-64, not two's-complement.** The platter/ring stream a
   value centered at `0x40` (64): `delta = value - 64` (>64 forward, <64 reverse).
   The current `flx4_map.jog_delta` uses two's-complement (`value if value<64
   else value-128`), which is WRONG for this hardware — a small forward nudge
   (65) currently decodes to a large reverse (-63). This design corrects it.
2. **Jog MIDI addresses** (note number/CC identical per deck; channel low-nibble
   distinguishes deck 1 = ch 0, deck 2 = ch 1):
   - Jog **touch** (finger on platter top): Note `0x36`, velocity ≠ 0 = on, 0 = off.
   - Jog **platter** turn (top surface): CC `0x22` when the unit's Vinyl mode is
     ON (hardware default), CC `0x23` when OFF. Handle both.
   - Jog **outer ring** turn (edge): CC `0x21`.
   - (Shift+platter "search" CC `0x29` and Shift+touch note `0x67` exist; not
     used in v1 beyond treating Shift via existing shift state.)
   - All values still to be confirmed on-device with LOG_MIDI.
3. **FL API for playhead:** `transport.getSongPos(mode=-1)` /
   `transport.setSongPos(position, mode=-1)` use normalized 0.0..1.0 (fraction of
   song). `FPT_Jog` only moves the selection cursor silently — NOT used.
   `transport.continuousMove(speed, startStop)` is the audible turntable-scrub
   primitive but is a start/stop toggle with a "scrub forever" hazard → deferred
   to a fast-follow validated on-device (see Out of scope).
4. **FL API for mixer:** `mixer.getTrackVolume(index, mode=0)` (0.0..1.0,
   0.8≈0dB), `mixer.setTrackVolume(index, volume, pickupMode)` with
   `midi.PIM_FollowGlobal` to avoid value jumps, `mixer.trackNumber()` (selected
   index), `mixer.setTrackNumber(index, flags)` with
   `midi.curfxScrollToMakeVisible`, `mixer.trackCount()`. Track 0 = Master.

## Architecture

New focused module `src/DDJ-FLX4/flx4_jog.py` owns all jog behavior; jog logic
stays out of `flx4_transport.py` (which keeps the buttons). The entry point
`device_DDJFLX4.py` routes jog messages to it.

```
device_DDJFLX4.handle_midi
  ├─ NOTE (ch,note) in flx4_map.JOG_TOUCH  → flx4_jog.handle_touch(ch, on)
  ├─ CC   (ch,cc)   in flx4_map.JOG_TURN   → flx4_jog.handle_turn(ch, cc, value)
  └─ (existing pad / transport / mixer routing unchanged)
```

`flx4_jog.py` depends on `flx4_map` (addresses + decode + step constants),
`flx4_state` (shift), and FL's `transport` / `mixer` modules.

## Behavior

`delta = flx4_map.jog_delta(value)` → corrected to `value - 64`.

**Left wheel (channel 0) — scrub & seek:**
- Outer ring (CC `0x21`): **seek** — coarse step. `pos = clamp(getSongPos() +
  delta * SEEK_STEP, 0.0, 1.0); setSongPos(pos)`.
- Platter (CC `0x22`/`0x23`): **fine scrub** — small step. Same call with
  `SCRUB_STEP` (< SEEK_STEP).
- Shift held: multiply step by `FAST_FACTOR` for fast seek.
- `handle_touch` records left-jog touch state in module state (reserved for the
  deferred audible-scrub mode; v1 behavior does not require it but we track it).

**Right wheel (channel 1) — ride the mix:**
- Turn (ring or platter): `idx = mixer.trackNumber(); vol =
  clamp(mixer.getTrackVolume(idx) + delta * VOL_STEP, 0.0, 1.0);
  mixer.setTrackVolume(idx, vol, midi.PIM_FollowGlobal)`.
- Shift + turn: switch selected track. `step = 1 if delta > 0 else -1; new =
  clamp(idx + step, 1, mixer.trackCount() - 1); mixer.setTrackNumber(new,
  midi.curfxScrollToMakeVisible)` (clamped to skip Master at index 0).

**Step constants (feel; tunable, in flx4_map):** `SEEK_STEP = 0.002`,
`SCRUB_STEP = 0.0005`, `VOL_STEP = 0.004`, `FAST_FACTOR = 5`. These are first
guesses; refine on-device.

## Map changes (`flx4_map.py`)

- Fix `jog_delta(value)` → `return value - 64`.
- Remove the old `JOG` dict's role in dispatch; replace with:
  - `JOG_TOUCH = {(0, 0x36): 0, (1, 0x36): 1}`
  - `JOG_RING  = {(0, 0x21): 0, (1, 0x21): 1}`
  - `JOG_PLATTER = {(0, 0x22): 0, (0, 0x23): 0, (1, 0x22): 1, (1, 0x23): 1}`
  - `JOG_TURN` = union of ring + platter (for dispatch membership), each value =
    deck; `flx4_jog` distinguishes ring vs platter via separate dicts for step size.
- Add step constants above. Keep all `# verify on-device` discipline.

## Dispatch changes (`device_DDJFLX4.py`)

- NOTE branch: after PADS/TRANSPORT, add `elif (ch, d1) in m.JOG_TOUCH →
  flx4_jog.handle_touch(ch, is_on)`.
- CC branch: replace the old `if (ch,d1) in m.JOG → flx4_transport.handle_jog`
  with `if (ch,d1) in m.JOG_TURN → flx4_jog.handle_turn(ch, d1, d2)`; else mixer.
- Remove `flx4_transport.handle_jog` (superseded) and its test, OR keep the
  function but stop routing to it. Decision: remove it to avoid dead paths.

## Stub additions (`tests/stubs/`)

- `transport.py`: `getSongPos(mode=-1)` returns stored `_pos` (default 0.0);
  `setSongPos(position, mode=-1)` records + updates `_pos`.
- `mixer.py`: `getTrackVolume(index, mode=0)` returns stored value (default 0.8);
  make `setTrackVolume` also update stored value; `setTrackNumber(track,
  flags=0)` records; `trackCount()` returns 8; `trackNumber()` returns a
  settable selected index (default 1).
- `midi.py`: add `PIM_FollowGlobal = 2`, `curfxScrollToMakeVisible = 1`.

## Testing (TDD, FL stubbed — runs on Arch)

- `jog_delta` offset-64 semantics: `jog_delta(64)==0`, `jog_delta(65)==1`,
  `jog_delta(63)==-1`, `jog_delta(127)==63`, `jog_delta(1)==-63`. (Replaces the
  old two's-complement test.)
- Left ring forward → `setSongPos` with increased pos; backward clamps at 0.0.
- Left platter uses a smaller step than the ring (assert the delta in pos is
  smaller for the same input).
- Shift + left → larger step (FAST_FACTOR).
- Right turn forward → `setTrackVolume(idx, 0.8 + delta*VOL_STEP, PIM_FollowGlobal)`;
  forward past 1.0 clamps to 1.0.
- Shift + right forward → `setTrackNumber(idx+1, curfxScrollToMakeVisible)`;
  clamps to `trackCount()-1` and never below 1.
- Dispatch: jog-touch note routes to `handle_touch`; jog-turn CC routes to
  `handle_turn`; a turn on ch 1 with shift held switches track.

## Out of scope (v1)

- Audible turntable-style scrub via `transport.continuousMove` — deferred until
  validated on the physical unit (runaway-scrub risk).
- Vinyl-mode auto-detection — we simply handle both platter CCs (`0x22`/`0x23`).
- Right-wheel "push" (the FLX4 jog has no push); track switching uses Shift+turn.
- LED feedback for jog state (lights feature is separately shelved).
```
