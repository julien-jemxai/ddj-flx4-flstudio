# DDJ-FLX4 → FL Studio MIDI Controller Script — Design

**Date:** 2026-06-11
**Status:** Approved design, pre-implementation

## Goal

Use a Pioneer DDJ-FLX4 as a **production controller** inside FL Studio on
**Windows**, without rekordbox or Serato. Deliver a custom FL Studio MIDI
Scripting (Python) device package: pads → drums, knobs/faders → mixer & plugin
params, transport buttons, jog-wheel scrub, and LED feedback.

## Environment constraints

- **Development happens on Arch Linux** (this machine). The controller and FL
  Studio live on a **separate Windows box**. No hardware or FL Studio is
  available during development.
- Consequences:
  - All automated testing uses **stubbed FL modules**; no live testing here.
  - Control numbers are grounded in Pioneer's official **DDJ-FLX4 MIDI Message
    List** PDF, then verified on the Windows box via a built-in **log mode**.
  - Final delivery is a folder + `INSTALL.md` to copy onto the Windows box.

## Prerequisites (documented in INSTALL.md, not code)

1. **Windows driver.** The FLX4 is *not* USB-MIDI class-compliant on Windows.
   Pioneer's small **DDJ-FLX4 driver** must be installed (separate from
   rekordbox/Serato) or FL Studio sees no MIDI device.
2. **MIDI mode.** The controller boots in native DJ mode. A power-on button
   combo (per the MIDI Message List) switches it to standard MIDI output.
3. **FL Studio 20.7+** (MIDI Scripting API). Controller enabled in
   MIDI Settings and assigned to the script.

## Architecture & file layout

Deployed to:
`%USERPROFILE%\Documents\Image-Line\FL Studio\Settings\Hardware\DDJ-FLX4\`

```
DDJ-FLX4/
├── device_DDJFLX4.py   # entry point: FL callbacks + dispatch only
├── flx4_map.py         # ALL note/CC numbers — single file tied to the MIDI Message List
├── flx4_pads.py        # 16 pads → FPC / Channel Rack + pad LED feedback
├── flx4_mixer.py       # knobs, EQs, faders, crossfader → mixer & plugin params
├── flx4_transport.py   # play/cue/sync/loop buttons + jog-wheel scrub
├── flx4_feedback.py    # LED sync: transport state, beat indicator, pads
├── flx4_state.py       # shared state: active deck, pad bank, shift held
└── INSTALL.md          # driver link, MIDI-mode combo, install + log-mode steps
```

FL loads one `device_*.py` entry point but adds the folder to `sys.path`, so
logic is split into focused modules. Each module has one purpose, talks to the
entry point through a dispatch table keyed on `(status, data1)`, and depends
only on `flx4_map` + FL API modules. Volatile, firmware-specific numbers are
isolated in `flx4_map.py`.

## Data flow

**Inbound (control → FL):**
```
FLX4 (MIDI mode) → driver → FL MIDI input
  → OnMidiMsg(event) → dispatch on (status, data1)
  → pads / mixer / transport module → FL API call
  → event.handled = True (or False to fall through to FL default)
```

**Outbound (FL → LEDs):** FL calls `OnRefresh(flags)` on state change and
`OnUpdateBeatIndicator(value)` on the metronome. `flx4_feedback.py` sends MIDI
back via `device.midiOutMsg` to light play/loop buttons, active pads, and the
beat pulse. Pad states are note-on velocities to pad notes per the message list.

**State** (`flx4_state.py`) holds only what MIDI doesn't convey: active deck,
current pad bank, SHIFT-held — enabling layered actions (e.g. SHIFT+Play).

## Error handling

- Unknown messages → ignored, `handled = False`.
- Missing FPC on selected channel / mixer track index out of range → guarded
  no-op, never an exception.
- Every callback wrapped defensively: a crashing device script silently
  disables itself in FL, so failures must degrade to no-op.

## Default control mapping

All assignments live in `flx4_map.py` and are trivially changeable.

| Control | Default action | FL API |
|---|---|---|
| 16 performance pads | FPC pads 1–16 on selected channel; fall back to Channel Rack preview if no FPC | `channels` / FPC note-on |
| Pad mode buttons | Switch pad bank (FPC bank / channel group) | `flx4_state` + `channels` |
| Channel faders (L/R) | Volume of the two focused mixer tracks | `mixer.setTrackVolume` |
| EQ Hi/Mid/Low + Color/Trim knobs | Focused plugin's parameters in order | `plugins.setParamValue` |
| Crossfader | Focused plugin param (macro-style) | `plugins.setParamValue` |
| Tempo faders | Selected channel pitch | `channels.setChannelPitch` |
| Browse encoder rotate / push | Move channel/pattern selection / toggle | `ui` / `channels` |
| Play / Shift+Play | Play-pause / Record toggle | `transport.start`, `transport.record` |
| Cue | Stop & return to start | `transport.stop` |
| Sync | Toggle metronome | `transport.globalTransport(FPT_Metronome)` |
| Loop | Toggle pattern/song mode | `transport.setLoopMode` |
| Jog wheel (touch+turn) | Scrub / jog the playhead | `transport.globalTransport(FPT_Jog)` |

**LEDs lit back:** Play (playing), Loop (mode), active FPC pads, beat pulse.

## Testing & verification

- **Unit tests on Arch (pytest, TDD).** FL modules (`device`, `transport`,
  `mixer`, `channels`, `plugins`, `ui`, `midi`) are stubbed in `tests/stubs/`
  on `sys.path`; stubs record calls. Tests feed a raw MIDI event into dispatch
  and assert the correct FL call with correct args (e.g. "pad 5 note-on →
  `channels.midiNoteOn(note X)`"; "channel fader CC → `mixer.setTrackVolume`").
  Pure logic — map lookup, 0–127 → 0.0–1.0 scaling, state transitions — is
  fully covered without FL or hardware.
- **Not testable here:** real FL behavior, LED feedback, actual control
  numbers. Verified on the Windows box via **log mode** — `OnMidiMsg` prints
  raw status/data1/data2 to FL's script console; wiggle every control, confirm
  or correct `flx4_map.py`.

## Delivery

The `DDJ-FLX4/` folder plus `INSTALL.md` covering: driver download link, the
MIDI-mode power-on combo, where to copy the folder, enabling the controller in
FL's MIDI settings, and how to run log mode for verification.

## Out of scope (YAGNI)

- DJ-style mixing/crossfade transitions (FL Studio is not a DJ app).
- Pad-mode layer parity with rekordbox (Hot Cue/Beat Jump semantics).
- Audio/ASIO routing — this is a MIDI control project only.
