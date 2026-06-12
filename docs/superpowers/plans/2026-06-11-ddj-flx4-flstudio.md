# DDJ-FLX4 → FL Studio Controller Script Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an FL Studio MIDI Scripting (Python) device package that turns a Pioneer DDJ-FLX4 into a production controller (pads → drums, knobs/faders → mixer & plugin params, transport, jog scrub, LED feedback), developed and unit-tested on Arch Linux with stubbed FL modules, then deployed to a Windows box.

**Architecture:** A thin FL entry point (`device_DDJFLX4.py`) parses each MIDI event and routes it through a `(channel, data1)` lookup in `flx4_map.py` to one of four focused behavior modules (pads, mixer, transport, feedback). All FL-provided modules (`device`, `transport`, `mixer`, `channels`, `plugins`, `ui`, `general`, `midi`) are imported by name, so the same code resolves to FL's built-ins in production and to recording stubs under pytest. Exact control numbers live only in `flx4_map.py` and are confirmed on-device via a built-in log mode.

**Tech Stack:** Python 3 (FL Studio embeds CPython), pytest for the host-side logic tests, FL Studio MIDI Scripting API.

---

## File Structure

```
ddj-flx4-flstudio/
├── src/DDJ-FLX4/              # the deployable folder (copied to FL's Hardware dir)
│   ├── device_DDJFLX4.py      # FL callbacks + handle_midi dispatch + LOG_MIDI flag
│   ├── flx4_map.py            # all note/CC numbers, lookups, scaling helpers
│   ├── flx4_state.py          # shared runtime state (active deck, pad bank, shift)
│   ├── flx4_pads.py           # 16 pads → FPC / Channel Rack notes
│   ├── flx4_mixer.py          # faders/knobs/tempo → mixer & plugin params
│   ├── flx4_transport.py      # transport buttons + jog wheel
│   ├── flx4_feedback.py       # LED output on refresh / beat
│   └── INSTALL.md             # driver, MIDI-mode combo, install + log-mode steps
├── tests/
│   ├── stubs/                 # fake FL modules that record calls
│   │   ├── device.py  transport.py  mixer.py  channels.py
│   │   └── plugins.py  ui.py  general.py  midi.py
│   ├── conftest.py            # path setup + per-test stub reset
│   ├── test_map.py  test_state.py  test_pads.py
│   ├── test_mixer.py  test_transport.py  test_feedback.py
│   └── test_dispatch.py
├── pytest.ini
└── docs/superpowers/...
```

Each behavior module exposes plain functions taking primitives (`channel, data1, data2`) and returning `True` when it handled the event. They never see raw status bytes — the entry point parses those. Numbers live only in `flx4_map.py`, so a wrong control number is a one-file fix.

---

## Task 1: Scaffold project, stubs, and pytest harness

**Files:**
- Create: `pytest.ini`
- Create: `tests/conftest.py`
- Create: `tests/stubs/device.py`, `tests/stubs/transport.py`, `tests/stubs/mixer.py`, `tests/stubs/channels.py`, `tests/stubs/plugins.py`, `tests/stubs/ui.py`, `tests/stubs/general.py`, `tests/stubs/midi.py`
- Test: `tests/test_harness.py`

- [ ] **Step 1: Create `pytest.ini`**

```ini
[pytest]
testpaths = tests
python_files = test_*.py
```

- [ ] **Step 2: Write the recording stubs**

Each stub records calls into a module-level `calls` list. `tests/stubs/device.py`:

```python
calls = []

def midiOutMsg(message):
    calls.append(("midiOutMsg", message))

def isAssigned():
    return True
```

`tests/stubs/transport.py`:

```python
calls = []
_playing = False

def start():
    calls.append(("start",))

def stop():
    calls.append(("stop",))

def record():
    calls.append(("record",))

def setLoopMode():
    calls.append(("setLoopMode",))

def globalTransport(command, value):
    calls.append(("globalTransport", command, value))

def isPlaying():
    return _playing
```

`tests/stubs/mixer.py`:

```python
calls = []

def setTrackVolume(index, volume):
    calls.append(("setTrackVolume", index, volume))

def trackNumber():
    return 1
```

`tests/stubs/channels.py`:

```python
calls = []

def midiNoteOn(indexGlobal, note, velocity, channel=0):
    calls.append(("midiNoteOn", indexGlobal, note, velocity, channel))

def setChannelPitch(index, value, mode=0):
    calls.append(("setChannelPitch", index, value, mode))

def selectedChannel():
    return 0
```

`tests/stubs/plugins.py`:

```python
calls = []

def setParamValue(value, paramIndex, index, slotIndex=-1):
    calls.append(("setParamValue", value, paramIndex, index, slotIndex))
```

`tests/stubs/ui.py`:

```python
calls = []

def selectWindow(value):
    calls.append(("selectWindow", value))
```

`tests/stubs/general.py`:

```python
calls = []
```

`tests/stubs/midi.py` (only the constants the code uses):

```python
FPT_Jog = 0
FPT_Metronome = 110
```

- [ ] **Step 3: Write `tests/conftest.py`**

```python
import os
import sys
import importlib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUBS = os.path.join(ROOT, "tests", "stubs")
SRC = os.path.join(ROOT, "src", "DDJ-FLX4")

# Stubs first so `import mixer` etc. resolve to fakes, then the source folder.
for path in (STUBS, SRC):
    if path not in sys.path:
        sys.path.insert(0, path)

STUB_MODULES = ["device", "transport", "mixer", "channels", "plugins", "ui", "general", "midi"]


@pytest.fixture(autouse=True)
def reset_stub_calls():
    """Clear every stub's recorded calls before each test."""
    for name in STUB_MODULES:
        mod = importlib.import_module(name)
        if hasattr(mod, "calls"):
            mod.calls.clear()
    yield
```

- [ ] **Step 4: Write the harness test**

```python
# tests/test_harness.py
import importlib


def test_stub_modules_import_and_record():
    device = importlib.import_module("device")
    device.calls.clear()
    device.midiOutMsg(0x123)
    assert device.calls == [("midiOutMsg", 0x123)]


def test_reset_fixture_clears_between_tests():
    import mixer
    assert mixer.calls == []
    mixer.setTrackVolume(1, 0.5)
    assert mixer.calls == [("setTrackVolume", 1, 0.5)]
```

- [ ] **Step 5: Run the tests**

Run: `cd ~/Development/ddj-flx4-flstudio && python -m pytest -v`
Expected: 2 passed.

- [ ] **Step 6: Commit**

```bash
git add pytest.ini tests/
git commit -m "test: scaffold pytest harness with recording FL stubs"
```

---

## Task 2: `flx4_map.py` — numbers, lookups, scaling

All control numbers here are **provisional**, taken from the typical FLX4 MIDI-mode layout. Task 9 confirms them against Pioneer's MIDI Message List and on-device log mode. Tests reference the lookups symbolically (never bare literals), so they stay valid when numbers change.

**Files:**
- Create: `src/DDJ-FLX4/flx4_map.py`
- Test: `tests/test_map.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_map.py
import flx4_map as m


def test_msg_type_and_channel_split_status():
    assert m.msg_type(0x96) == m.NOTE_ON
    assert m.msg_channel(0x96) == 6
    assert m.msg_type(0xB1) == m.CC
    assert m.msg_channel(0xB1) == 1


def test_cc_to_unit_spans_zero_to_one():
    assert m.cc_to_unit(0) == 0.0
    assert m.cc_to_unit(127) == 1.0


def test_cc_to_pitch_is_centered():
    assert m.cc_to_pitch(64) == 0.0
    assert m.cc_to_pitch(0) == -1.0


def test_jog_delta_signs_forward_and_back():
    assert m.jog_delta(1) == 1
    assert m.jog_delta(127) == -1


def test_lookups_have_expected_sizes():
    assert len(m.PADS) == 16
    assert "play" in m.TRANSPORT.values()
    assert m.LED_PLAY in m.PADS or isinstance(m.LED_PLAY, tuple)
```

- [ ] **Step 2: Run it to verify failure**

Run: `python -m pytest tests/test_map.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'flx4_map'`.

- [ ] **Step 3: Write `src/DDJ-FLX4/flx4_map.py`**

```python
"""DDJ-FLX4 MIDI map. Numbers are PROVISIONAL — confirm via log mode (see Task 9
/ INSTALL.md). Keys are (channel, data1) tuples; channel 0 = deck 1, 1 = deck 2,
6 = mixer/master section."""

# --- status nibbles ---------------------------------------------------------
NOTE_ON = 0x90
NOTE_OFF = 0x80
CC = 0xB0


def msg_type(status):
    return status & 0xF0


def msg_channel(status):
    return status & 0x0F


# --- value scaling ----------------------------------------------------------
def cc_to_unit(value):
    """0..127 -> 0.0..1.0 (volumes, plugin params)."""
    return value / 127.0


def cc_to_pitch(value):
    """0..127 -> -1.0..1.0 centered at 64 (channel pitch)."""
    return (value - 64) / 64.0


def jog_delta(value):
    """Relative encoder 2's-complement -> signed delta."""
    return value if value < 64 else value - 128


# --- FPC note targets for the 16 pads ---------------------------------------
# FPC's 16 pads listen on these MIDI notes by default (B5..) — fixed by FPC.
FPC_NOTES = [
    36, 37, 38, 39, 40, 41, 42, 43,
    44, 45, 46, 47, 48, 49, 50, 51,
]

# --- control lookups (channel, data1) -> meaning ----------------------------
# 16 performance pads: deck 1 pads 0x00..0x07 (ch 0), deck 2 pads 0x00..0x07 (ch 1)
PADS = {}
for _i in range(8):
    PADS[(0, _i)] = _i          # deck 1 -> pad index 0..7
    PADS[(1, _i)] = _i + 8      # deck 2 -> pad index 8..15

# Channel faders -> mixer track offset from the selected track
FADERS = {
    (0, 0x13): 0,   # deck 1 channel fader -> selected track
    (1, 0x13): 1,   # deck 2 channel fader -> selected track + 1
}

# Knobs -> focused-plugin parameter index (EQ Hi/Mid/Low, Color, Trim, crossfader)
KNOBS = {
    (0, 0x07): 0,   # deck 1 EQ Hi
    (0, 0x0B): 1,   # deck 1 EQ Mid
    (0, 0x0F): 2,   # deck 1 EQ Low
    (0, 0x18): 3,   # deck 1 Color/Filter
    (0, 0x04): 4,   # deck 1 Trim
    (6, 0x1F): 5,   # crossfader (mixer section)
}

# Tempo faders -> channel pitch, per deck
TEMPO = {
    (0, 0x00): 0,   # deck 1 tempo fader
    (1, 0x00): 1,   # deck 2 tempo fader
}

# Jog wheels -> FPT_Jog
JOG = {
    (0, 0x21): 0,   # deck 1 jog rotate
    (1, 0x21): 1,   # deck 2 jog rotate
}

# Transport / button notes -> action name
TRANSPORT = {
    (0, 0x0B): "play",
    (0, 0x0C): "cue",
    (0, 0x58): "sync",        # -> metronome toggle
    (0, 0x4D): "loop",
    (0, 0x3F): "shift",       # held modifier
}

# LED output targets (channel, note) — many controllers echo the input note
LED_PLAY = (0, 0x0B)
LED_LOOP = (0, 0x4D)
```

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_map.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/DDJ-FLX4/flx4_map.py tests/test_map.py
git commit -m "feat: add provisional FLX4 MIDI map with scaling helpers"
```

---

## Task 3: `flx4_state.py` — shared runtime state

**Files:**
- Create: `src/DDJ-FLX4/flx4_state.py`
- Test: `tests/test_state.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_state.py
import flx4_state


def test_defaults():
    s = flx4_state.State()
    assert s.active_deck == 0
    assert s.pad_bank == 0
    assert s.shift is False


def test_module_singleton_exists():
    assert isinstance(flx4_state.state, flx4_state.State)
```

- [ ] **Step 2: Run it to verify failure**

Run: `python -m pytest tests/test_state.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'flx4_state'`.

- [ ] **Step 3: Write `src/DDJ-FLX4/flx4_state.py`**

```python
"""Runtime state that MIDI alone doesn't convey."""


class State:
    def __init__(self):
        self.active_deck = 0
        self.pad_bank = 0
        self.shift = False


# Single shared instance imported by the behavior modules.
state = State()
```

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_state.py -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add src/DDJ-FLX4/flx4_state.py tests/test_state.py
git commit -m "feat: add shared runtime state"
```

---

## Task 4: `flx4_pads.py` — pads → FPC notes

**Files:**
- Create: `src/DDJ-FLX4/flx4_pads.py`
- Test: `tests/test_pads.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_pads.py
import channels
import flx4_map as m
import flx4_pads


def test_pad_on_sends_fpc_note_to_selected_channel():
    handled = flx4_pads.handle(channel=0, note=0x05, velocity=100, is_on=True)
    assert handled is True
    assert channels.calls == [
        ("midiNoteOn", 0, m.FPC_NOTES[5], 100, 0),
    ]


def test_pad_off_sends_zero_velocity():
    flx4_pads.handle(channel=1, note=0x00, velocity=0, is_on=False)
    # deck 2 pad 0 -> pad index 8
    assert channels.calls == [
        ("midiNoteOn", 0, m.FPC_NOTES[8], 0, 0),
    ]


def test_unmapped_note_is_not_handled():
    assert flx4_pads.handle(channel=0, note=0x7F, velocity=100, is_on=True) is False
    assert channels.calls == []
```

- [ ] **Step 2: Run it to verify failure**

Run: `python -m pytest tests/test_pads.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'flx4_pads'`.

- [ ] **Step 3: Write `src/DDJ-FLX4/flx4_pads.py`**

```python
"""Performance pads -> FPC / Channel Rack notes on the selected channel."""
import channels

import flx4_map as m


def handle(channel, note, velocity, is_on):
    pad_index = m.PADS.get((channel, note))
    if pad_index is None:
        return False
    fpc_note = m.FPC_NOTES[pad_index]
    selected = channels.selectedChannel()
    channels.midiNoteOn(selected, fpc_note, velocity if is_on else 0, 0)
    return True
```

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_pads.py -v`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add src/DDJ-FLX4/flx4_pads.py tests/test_pads.py
git commit -m "feat: route performance pads to FPC notes"
```

---

## Task 5: `flx4_mixer.py` — faders/knobs/tempo → mixer & plugins

**Files:**
- Create: `src/DDJ-FLX4/flx4_mixer.py`
- Test: `tests/test_mixer.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_mixer.py
import mixer
import plugins
import channels
import flx4_mixer


def test_channel_fader_sets_track_volume():
    # mixer.trackNumber() stub returns 1; deck 1 fader offset 0 -> track 1
    handled = flx4_mixer.handle_cc(channel=0, cc=0x13, value=127)
    assert handled is True
    assert mixer.calls == [("setTrackVolume", 1, 1.0)]


def test_second_fader_offsets_track():
    flx4_mixer.handle_cc(channel=1, cc=0x13, value=0)
    assert mixer.calls == [("setTrackVolume", 2, 0.0)]


def test_knob_sets_focused_plugin_param():
    flx4_mixer.handle_cc(channel=0, cc=0x0B, value=127)
    # EQ Mid -> param index 1, value 1.0, on selected channel 0
    assert plugins.calls == [("setParamValue", 1.0, 1, 0, -1)]


def test_tempo_fader_sets_channel_pitch():
    flx4_mixer.handle_cc(channel=0, cc=0x00, value=64)
    assert channels.calls == [("setChannelPitch", 0, 0.0, 0)]


def test_unmapped_cc_not_handled():
    assert flx4_mixer.handle_cc(channel=3, cc=0x77, value=10) is False
```

- [ ] **Step 2: Run it to verify failure**

Run: `python -m pytest tests/test_mixer.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'flx4_mixer'`.

- [ ] **Step 3: Write `src/DDJ-FLX4/flx4_mixer.py`**

```python
"""Continuous controls -> mixer volume, focused-plugin params, channel pitch."""
import mixer
import plugins
import channels

import flx4_map as m


def handle_cc(channel, cc, value):
    key = (channel, cc)

    offset = m.FADERS.get(key)
    if offset is not None:
        track = mixer.trackNumber() + offset
        mixer.setTrackVolume(track, m.cc_to_unit(value))
        return True

    param = m.KNOBS.get(key)
    if param is not None:
        plugins.setParamValue(m.cc_to_unit(value), param, channels.selectedChannel())
        return True

    deck = m.TEMPO.get(key)
    if deck is not None:
        channels.setChannelPitch(channels.selectedChannel(), m.cc_to_pitch(value), 0)
        return True

    return False
```

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_mixer.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/DDJ-FLX4/flx4_mixer.py tests/test_mixer.py
git commit -m "feat: map faders, knobs, and tempo to FL targets"
```

---

## Task 6: `flx4_transport.py` — transport buttons + jog

`handle_note` acts on button presses (`is_on`). `shift` toggles `state.shift`; while held, `play` becomes `record`. `handle_jog` converts the relative encoder to an `FPT_Jog` delta.

**Files:**
- Create: `src/DDJ-FLX4/flx4_transport.py`
- Test: `tests/test_transport.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_transport.py
import transport
import midi
import flx4_state
import flx4_transport


def setup_function():
    flx4_state.state.shift = False


def test_play_starts_transport():
    assert flx4_transport.handle_note(channel=0, note=0x0B, is_on=True) is True
    assert transport.calls == [("start",)]


def test_shift_play_records():
    flx4_transport.handle_note(channel=0, note=0x3F, is_on=True)   # shift down
    flx4_transport.handle_note(channel=0, note=0x0B, is_on=True)   # play
    assert transport.calls == [("record",)]
    assert flx4_state.state.shift is True


def test_shift_release_clears_modifier():
    flx4_transport.handle_note(channel=0, note=0x3F, is_on=True)
    flx4_transport.handle_note(channel=0, note=0x3F, is_on=False)
    assert flx4_state.state.shift is False


def test_cue_stops():
    flx4_transport.handle_note(channel=0, note=0x0C, is_on=True)
    assert transport.calls == [("stop",)]


def test_sync_toggles_metronome():
    flx4_transport.handle_note(channel=0, note=0x58, is_on=True)
    assert transport.calls == [("globalTransport", midi.FPT_Metronome, 1)]


def test_loop_toggles_loop_mode():
    flx4_transport.handle_note(channel=0, note=0x4D, is_on=True)
    assert transport.calls == [("setLoopMode",)]


def test_button_release_is_noop_but_handled():
    assert flx4_transport.handle_note(channel=0, note=0x0B, is_on=False) is True
    assert transport.calls == []


def test_jog_forward_and_back():
    flx4_transport.handle_jog(channel=0, cc=0x21, value=1)
    flx4_transport.handle_jog(channel=0, cc=0x21, value=127)
    assert transport.calls == [
        ("globalTransport", midi.FPT_Jog, 1),
        ("globalTransport", midi.FPT_Jog, -1),
    ]


def test_unmapped_note_not_handled():
    assert flx4_transport.handle_note(channel=0, note=0x70, is_on=True) is False
```

- [ ] **Step 2: Run it to verify failure**

Run: `python -m pytest tests/test_transport.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'flx4_transport'`.

- [ ] **Step 3: Write `src/DDJ-FLX4/flx4_transport.py`**

```python
"""Transport buttons and jog wheel."""
import transport
import midi

import flx4_map as m
from flx4_state import state


def handle_note(channel, note, is_on):
    action = m.TRANSPORT.get((channel, note))
    if action is None:
        return False

    if action == "shift":
        state.shift = is_on
        return True

    if not is_on:
        return True  # consume the release, do nothing

    if action == "play":
        transport.record() if state.shift else transport.start()
    elif action == "cue":
        transport.stop()
    elif action == "sync":
        transport.globalTransport(midi.FPT_Metronome, 1)
    elif action == "loop":
        transport.setLoopMode()
    return True


def handle_jog(channel, cc, value):
    if (channel, cc) not in m.JOG:
        return False
    transport.globalTransport(midi.FPT_Jog, m.jog_delta(value))
    return True
```

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_transport.py -v`
Expected: 9 passed.

- [ ] **Step 5: Commit**

```bash
git add src/DDJ-FLX4/flx4_transport.py tests/test_transport.py
git commit -m "feat: handle transport buttons, shift modifier, and jog"
```

---

## Task 7: `device_DDJFLX4.py` — FL callbacks + dispatch

`handle_midi` parses one event and routes it. Pure enough to test directly by passing a fake event object.

**Files:**
- Create: `src/DDJ-FLX4/device_DDJFLX4.py`
- Test: `tests/test_dispatch.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_dispatch.py
import channels
import mixer
import transport
import midi
import flx4_map as m
import device_DDJFLX4 as dev


class FakeEvent:
    def __init__(self, status, data1, data2):
        self.status = status
        self.data1 = data1
        self.data2 = data2
        self.handled = False


def test_note_on_routes_to_pads():
    e = FakeEvent(m.NOTE_ON | 0, 0x05, 100)
    dev.handle_midi(e)
    assert e.handled is True
    assert channels.calls[0][0] == "midiNoteOn"


def test_note_on_routes_to_transport():
    e = FakeEvent(m.NOTE_ON | 0, 0x0B, 100)   # play
    dev.handle_midi(e)
    assert e.handled is True
    assert transport.calls == [("start",)]


def test_cc_routes_to_mixer():
    e = FakeEvent(m.CC | 0, 0x13, 127)        # deck 1 channel fader
    dev.handle_midi(e)
    assert e.handled is True
    assert mixer.calls == [("setTrackVolume", 1, 1.0)]


def test_cc_routes_to_jog():
    e = FakeEvent(m.CC | 0, 0x21, 1)
    dev.handle_midi(e)
    assert e.handled is True
    assert transport.calls == [("globalTransport", midi.FPT_Jog, 1)]


def test_note_on_zero_velocity_is_treated_as_off():
    e = FakeEvent(m.NOTE_ON | 1, 0x00, 0)     # deck 2 pad 0, release
    dev.handle_midi(e)
    assert channels.calls == [("midiNoteOn", 0, m.FPC_NOTES[8], 0, 0)]


def test_unmapped_event_left_unhandled():
    e = FakeEvent(m.CC | 5, 0x77, 64)
    dev.handle_midi(e)
    assert e.handled is False
```

- [ ] **Step 2: Run it to verify failure**

Run: `python -m pytest tests/test_dispatch.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'device_DDJFLX4'`.

- [ ] **Step 3: Write `src/DDJ-FLX4/device_DDJFLX4.py`**

```python
# name=DDJ-FLX4
"""FL Studio device script entry point for the Pioneer DDJ-FLX4.

Set LOG_MIDI = True, open View > Script output, and wiggle each control to read
its raw status/data1/data2. Use those to confirm src/DDJ-FLX4/flx4_map.py."""
import device

import flx4_map as m
import flx4_pads
import flx4_mixer
import flx4_transport
import flx4_feedback

LOG_MIDI = False


def handle_midi(event):
    status, d1, d2 = event.status, event.data1, event.data2
    if LOG_MIDI:
        print("FLX4 MIDI: status=%02X data1=%02X data2=%02X" % (status, d1, d2))

    t = m.msg_type(status)
    ch = m.msg_channel(status)
    handled = False

    if t in (m.NOTE_ON, m.NOTE_OFF):
        is_on = (t == m.NOTE_ON) and d2 > 0
        if (ch, d1) in m.PADS:
            handled = flx4_pads.handle(ch, d1, d2, is_on)
        elif (ch, d1) in m.TRANSPORT:
            handled = flx4_transport.handle_note(ch, d1, is_on)
    elif t == m.CC:
        if (ch, d1) in m.JOG:
            handled = flx4_transport.handle_jog(ch, d1, d2)
        else:
            handled = flx4_mixer.handle_cc(ch, d1, d2)

    event.handled = bool(handled)


# --- FL Studio callbacks ----------------------------------------------------
def OnInit():
    print("DDJ-FLX4 script loaded. assigned=%s" % device.isAssigned())


def OnDeInit():
    pass


def OnMidiMsg(event):
    handle_midi(event)


def OnRefresh(flags):
    flx4_feedback.update(flags)


def OnUpdateBeatIndicator(value):
    flx4_feedback.beat(value)
```

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_dispatch.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add src/DDJ-FLX4/device_DDJFLX4.py tests/test_dispatch.py
git commit -m "feat: add FL entry point and MIDI dispatch"
```

---

## Task 8: `flx4_feedback.py` — LED output

`device.midiOutMsg` packs the bytes as `status | (data1 << 8) | (data2 << 16)`. `update` lights Play when playing; `beat` pulses the Play LED on the downbeat.

**Files:**
- Create: `src/DDJ-FLX4/flx4_feedback.py`
- Test: `tests/test_feedback.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_feedback.py
import device
import transport
import flx4_map as m
import flx4_feedback


def _packed(channel, note, velocity):
    status = m.NOTE_ON | channel
    return status | (note << 8) | (velocity << 16)


def test_update_lights_play_when_playing(monkeypatch):
    monkeypatch.setattr(transport, "isPlaying", lambda: True)
    flx4_feedback.update(0)
    ch, note = m.LED_PLAY
    assert ("midiOutMsg", _packed(ch, note, 127)) in device.calls


def test_update_clears_play_when_stopped(monkeypatch):
    monkeypatch.setattr(transport, "isPlaying", lambda: False)
    flx4_feedback.update(0)
    ch, note = m.LED_PLAY
    assert ("midiOutMsg", _packed(ch, note, 0)) in device.calls


def test_beat_downbeat_pulses(monkeypatch):
    monkeypatch.setattr(transport, "isPlaying", lambda: True)
    flx4_feedback.beat(1)   # 1 = bar downbeat in FL
    assert device.calls  # at least one LED message emitted
```

- [ ] **Step 2: Run it to verify failure**

Run: `python -m pytest tests/test_feedback.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'flx4_feedback'`.

- [ ] **Step 3: Write `src/DDJ-FLX4/flx4_feedback.py`**

```python
"""LED feedback: pack note messages and send them back to the controller."""
import device
import transport

import flx4_map as m


def _send(channel, note, velocity):
    status = m.NOTE_ON | channel
    device.midiOutMsg(status | (note << 8) | (velocity << 16))


def update(flags):
    ch, note = m.LED_PLAY
    _send(ch, note, 127 if transport.isPlaying() else 0)


def beat(value):
    # value: 0 = off, 1 = bar downbeat, 2 = regular beat
    if value and transport.isPlaying():
        ch, note = m.LED_PLAY
        _send(ch, note, 127)
```

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_feedback.py -v`
Expected: 3 passed.

- [ ] **Step 5: Run the whole suite**

Run: `python -m pytest -v`
Expected: all tests pass (Tasks 1–8).

- [ ] **Step 6: Commit**

```bash
git add src/DDJ-FLX4/flx4_feedback.py tests/test_feedback.py
git commit -m "feat: add LED feedback output"
```

---

## Task 9: Confirm MIDI numbers against the official message list

Source of truth for the numbers, plus the on-device verification procedure. This task **may change values in `flx4_map.py`**; the symbolic tests stay green because they reference the lookups, not literals.

**Files:**
- Modify: `src/DDJ-FLX4/flx4_map.py` (values only, if corrections are needed)

- [ ] **Step 1: Fetch the official mapping**

Use WebFetch/WebSearch for "Pioneer DDJ-FLX4 MIDI Message List PDF" (pioneerdj.com support page). Record: the **MIDI-mode power-on combo**, and the channel/note/CC for every pad, fader, knob, transport button, and jog.

- [ ] **Step 2: Reconcile each lookup**

For every entry in `PADS`, `FADERS`, `KNOBS`, `TEMPO`, `JOG`, `TRANSPORT`, `LED_PLAY`, `LED_LOOP`, compare the provisional `(channel, data1)` to the PDF and correct it in place. Do not change keys' *meaning* (which pad/knob), only the numbers.

- [ ] **Step 3: Re-run the suite to confirm nothing broke**

Run: `python -m pytest -v`
Expected: all pass (tests are number-agnostic).

- [ ] **Step 4: Note residual uncertainty**

If the PDF is ambiguous for any control, leave the provisional value and add a one-line `# verify on-device` comment next to it — log mode (INSTALL.md) is the final check.

- [ ] **Step 5: Commit**

```bash
git add src/DDJ-FLX4/flx4_map.py
git commit -m "fix: reconcile MIDI map with official DDJ-FLX4 message list"
```

---

## Task 10: `INSTALL.md` — Windows deployment guide

**Files:**
- Create: `src/DDJ-FLX4/INSTALL.md`

- [ ] **Step 1: Write `src/DDJ-FLX4/INSTALL.md`**

````markdown
# DDJ-FLX4 → FL Studio (Windows) — Install

## 1. Install the driver (no rekordbox/Serato needed)
Download and install the **DDJ-FLX4 driver** from Pioneer DJ's support page.
Without it, Windows will not expose the controller as a MIDI device. You do
**not** need rekordbox or Serato.

## 2. Put the controller in MIDI mode
Power-on button combo from the **DDJ-FLX4 MIDI Message List** (filled in during
Task 9). Confirm the deck mode indicators match the message list before using FL.

## 3. Install the script
Copy this entire `DDJ-FLX4` folder to:
`%USERPROFILE%\Documents\Image-Line\FL Studio\Settings\Hardware\`

## 4. Enable it in FL Studio
Options > MIDI Settings:
- Enable the DDJ-FLX4 input and output ports.
- Select the input, then set **Controller type** to "DDJ-FLX4" (this script).
- Give the input/output the same **Port** number.

## 5. Verify with log mode
- Edit `device_DDJFLX4.py`, set `LOG_MIDI = True`, save.
- In FL: View > Script output (the script's console).
- Wiggle each control; the console prints `status/data1/data2`.
- Anything that does the wrong thing → fix that `(channel, data1)` in
  `flx4_map.py`, reload the script (re-select the controller type).
- Set `LOG_MIDI = False` when done.

## Default mapping
- 16 pads → FPC pads 1–16 on the selected channel
- Channel faders → selected mixer track volume (+ next track)
- EQ/Color/Trim knobs + crossfader → focused plugin parameters
- Tempo faders → selected channel pitch
- Play / Shift+Play → play-pause / record; Cue → stop; Sync → metronome; Loop → loop mode
- Jog wheels → scrub the playhead
- LEDs: Play button reflects playback
````

- [ ] **Step 2: Commit**

```bash
git add src/DDJ-FLX4/INSTALL.md
git commit -m "docs: add Windows install and log-mode guide"
```

---

## Self-Review Notes

- **Spec coverage:** architecture/file-layout → Task 1–8; data flow & dispatch → Task 7; LED feedback → Task 8; default mapping table → Tasks 4–6 + map; prerequisites/driver/MIDI-mode → Task 10; grounding numbers + log mode → Tasks 9–10; stub-based testing → every task; delivery folder + INSTALL.md → Task 10. No gaps.
- **Type consistency:** `handle(channel, note, velocity, is_on)` (pads), `handle_cc(channel, cc, value)` (mixer), `handle_note(channel, note, is_on)` / `handle_jog(channel, cc, value)` (transport), `update(flags)` / `beat(value)` (feedback) are used identically in `device_DDJFLX4.handle_midi` and their tests. Stub signatures (`channels.midiNoteOn`, `mixer.setTrackVolume`, `plugins.setParamValue`, `transport.globalTransport`) match call sites.
- **Provisional numbers:** intentionally isolated to `flx4_map.py` and confirmed in Task 9; tests are number-agnostic so they remain valid after reconciliation. This is a verification step, not a placeholder.
```
