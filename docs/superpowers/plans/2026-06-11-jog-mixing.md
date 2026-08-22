# Jog Wheels for Studio Mixing — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Left jog scrubs/seeks the song playhead; right jog rides the selected mixer track's volume (Shift+turn switches track). Also corrects the jog decode to the FLX4's offset-64 convention.

**Architecture:** New `flx4_jog.py` module owns jog behavior; `device_DDJFLX4.py` routes jog touch (note) and turn (CC) messages to it. Numbers live in `flx4_map.py`. FL modules stubbed for tests; runs on Linux.

**Tech Stack:** Python 3, pytest, FL Studio MIDI Scripting API.

---

## Task 1: Extend FL stubs for song position + mixer

**Files:**
- Modify: `tests/stubs/transport.py`, `tests/stubs/mixer.py`, `tests/stubs/midi.py`
- Test: `tests/test_harness.py` (append)

- [ ] **Step 1: Append a failing harness test** to `tests/test_harness.py`:

```python
def test_new_stub_surface_exists():
    import transport, mixer, midi
    assert transport.getSongPos() == 0.0
    transport.setSongPos(0.25)
    assert ("setSongPos", 0.25) in transport.calls
    assert mixer.getTrackVolume(1) == 0.8
    mixer.setTrackVolume(1, 0.5, midi.PIM_FollowGlobal)
    assert ("setTrackVolume", 1, 0.5, midi.PIM_FollowGlobal) in mixer.calls
    mixer.setTrackNumber(3, midi.curfxScrollToMakeVisible)
    assert ("setTrackNumber", 3, midi.curfxScrollToMakeVisible) in mixer.calls
    assert mixer.trackCount() == 8
```

- [ ] **Step 2: Run it, expect failure**

Run: `.venv/bin/python -m pytest tests/test_harness.py -v`
Expected: FAIL (AttributeError: module 'transport' has no attribute 'getSongPos').

- [ ] **Step 3: Add to `tests/stubs/transport.py`** (append these functions; keep existing ones):

```python
def getSongPos(mode=-1):
    return 0.0


def setSongPos(position, mode=-1):
    calls.append(("setSongPos", position))
```

- [ ] **Step 4: Edit `tests/stubs/mixer.py`** to this full content (extends, keeps `setTrackVolume`/`trackNumber` behavior; `setTrackVolume` now records the pickup arg only when given):

```python
calls = []


def setTrackVolume(index, volume, pickupMode=None):
    if pickupMode is None:
        calls.append(("setTrackVolume", index, volume))
    else:
        calls.append(("setTrackVolume", index, volume, pickupMode))


def getTrackVolume(index, mode=0):
    return 0.8


def trackNumber():
    return 1


def setTrackNumber(trackNumber, flags=0):
    calls.append(("setTrackNumber", trackNumber, flags))


def trackCount():
    return 8
```

- [ ] **Step 5: Add to `tests/stubs/midi.py`** (append; keep FPT_Jog/FPT_Metronome/FPT_Play):

```python
PIM_FollowGlobal = 2
curfxScrollToMakeVisible = 1
```

- [ ] **Step 6: Run full suite**

Run: `.venv/bin/python -m pytest -v`
Expected: all pass (existing `test_mixer.py` still green — 2-arg `setTrackVolume` still records a 3-tuple — plus the new harness test).

- [ ] **Step 7: Commit**

```bash
cd /home/crom/Development/ddj-flx4-flstudio
git add tests/stubs/ tests/test_harness.py
git commit -m "test: extend FL stubs with song position and mixer surface"
```

---

## Task 2: Correct jog decode + add jog address maps to flx4_map

**Files:**
- Modify: `src/DDJ-FLX4/flx4_map.py`
- Modify: `tests/test_map.py`

- [ ] **Step 1: Update the jog_delta test** in `tests/test_map.py`. Replace the existing `test_jog_delta_signs_forward_and_back` with:

```python
def test_jog_delta_is_offset_64():
    # FLX4 jog is centered at 64 (offset-64), NOT two's-complement.
    assert m.jog_delta(64) == 0
    assert m.jog_delta(65) == 1
    assert m.jog_delta(63) == -1
    assert m.jog_delta(127) == 63
    assert m.jog_delta(1) == -63


def test_jog_maps_present():
    assert m.JOG_TOUCH == {(0, 0x36): 0, (1, 0x36): 1}
    assert (0, 0x21) in m.JOG_RING and (1, 0x21) in m.JOG_RING
    assert (0, 0x22) in m.JOG_PLATTER and (0, 0x23) in m.JOG_PLATTER
    # JOG_TURN is the union used for dispatch membership
    assert (0, 0x21) in m.JOG_TURN and (0, 0x22) in m.JOG_TURN
    assert m.SCRUB_STEP < m.SEEK_STEP and m.FAST_FACTOR > 1
```

- [ ] **Step 2: Run, expect failure**

Run: `.venv/bin/python -m pytest tests/test_map.py -v`
Expected: FAIL (jog_delta(65) currently returns -63; JOG_TOUCH undefined).

- [ ] **Step 3: Edit `src/DDJ-FLX4/flx4_map.py`.** Change `jog_delta`:

```python
def jog_delta(value):
    """FLX4 jog is offset-64: center 64, >64 forward, <64 reverse."""
    return value - 64
```

- [ ] **Step 4: In `src/DDJ-FLX4/flx4_map.py`, replace the existing `JOG` block** (the `JOG = {(0, 0x21): 0, (1, 0x21): 1}` dict and its comment) with:

```python
# Jog wheels. Touch = Note 0x36; ring (edge) = CC 0x21; platter (top surface) =
# CC 0x22 (Vinyl mode ON, hardware default) or 0x23 (Vinyl OFF). Channel = deck.
# Decode is offset-64 (see jog_delta). All # verify on-device.
JOG_TOUCH = {(0, 0x36): 0, (1, 0x36): 1}
JOG_RING = {(0, 0x21): 0, (1, 0x21): 1}
JOG_PLATTER = {(0, 0x22): 0, (0, 0x23): 0, (1, 0x22): 1, (1, 0x23): 1}
JOG_TURN = {}
JOG_TURN.update(JOG_RING)
JOG_TURN.update(JOG_PLATTER)

# Jog feel constants (normalized song-pos / volume deltas per unit of jog_delta).
# First guesses — tune on-device.
SEEK_STEP = 0.002      # outer ring: coarse seek through the song
SCRUB_STEP = 0.0005    # platter: fine scrub
VOL_STEP = 0.004       # right jog: volume change per unit delta
FAST_FACTOR = 5        # Shift multiplier for fast seek
```

- [ ] **Step 5: Run the map tests + full suite**

Run: `.venv/bin/python -m pytest tests/test_map.py -v` (expect pass), then `.venv/bin/python -m pytest -v`.
Expected: `test_map.py` passes. NOTE: `test_transport.py::test_jog_forward_and_back` and `test_dispatch.py::test_cc_routes_to_jog` will now FAIL because the old `JOG` dict is gone — that is expected and fixed in Task 4. If you want the suite fully green before Task 4, you may temporarily `-k "not jog or jog_delta or jog_maps"`; otherwise proceed to Task 3 and 4 which repair them. Do not delete those tests here.

- [ ] **Step 6: Commit**

```bash
cd /home/crom/Development/ddj-flx4-flstudio
git add src/DDJ-FLX4/flx4_map.py tests/test_map.py
git commit -m "feat: correct jog decode to offset-64 and add jog address maps"
```

---

## Task 3: New flx4_jog module (scrub + ride volume)

**Files:**
- Create: `src/DDJ-FLX4/flx4_jog.py`
- Test: `tests/test_jog.py`

- [ ] **Step 1: Create `tests/test_jog.py`:**

```python
import transport
import mixer
import midi
import flx4_map as m
import flx4_state
import flx4_jog


def setup_function():
    flx4_state.state.shift = False
    flx4_jog.jog.touched[0] = False
    flx4_jog.jog.touched[1] = False


# --- touch ---
def test_touch_sets_and_clears_state():
    assert flx4_jog.handle_touch(0, True) is True
    assert flx4_jog.jog.touched[0] is True
    flx4_jog.handle_touch(0, False)
    assert flx4_jog.jog.touched[0] is False


# --- left wheel: scrub/seek ---
def test_left_ring_forward_moves_songpos_up():
    flx4_jog.handle_turn(0, 0x21, 65)   # delta +1, ring -> SEEK_STEP
    assert ("setSongPos", 0.0 + 1 * m.SEEK_STEP) in transport.calls


def test_left_reverse_clamps_at_zero():
    flx4_jog.handle_turn(0, 0x21, 1)    # delta -63 -> negative -> clamp 0.0
    assert ("setSongPos", 0.0) in transport.calls


def test_left_platter_step_smaller_than_ring():
    flx4_jog.handle_turn(0, 0x21, 65)   # ring
    ring_pos = transport.calls[-1][1]
    transport.calls.clear()
    flx4_jog.handle_turn(0, 0x22, 65)   # platter
    platter_pos = transport.calls[-1][1]
    assert platter_pos < ring_pos


def test_shift_left_uses_fast_factor():
    flx4_jog.handle_turn(0, 0x21, 65)
    normal = transport.calls[-1][1]
    transport.calls.clear()
    flx4_state.state.shift = True
    flx4_jog.handle_turn(0, 0x21, 65)
    fast = transport.calls[-1][1]
    assert fast == normal * m.FAST_FACTOR


# --- right wheel: ride volume ---
def test_right_forward_raises_selected_track_volume():
    flx4_jog.handle_turn(1, 0x21, 65)   # delta +1, idx=1, base vol 0.8
    assert ("setTrackVolume", 1, 0.8 + 1 * m.VOL_STEP, midi.PIM_FollowGlobal) in mixer.calls


def test_right_forward_clamps_at_one():
    flx4_jog.handle_turn(1, 0x21, 127)  # delta +63 -> 0.8+0.252 -> clamp 1.0
    assert ("setTrackVolume", 1, 1.0, midi.PIM_FollowGlobal) in mixer.calls


def test_shift_right_switches_track_up(monkeypatch):
    flx4_state.state.shift = True
    flx4_jog.handle_turn(1, 0x21, 65)   # forward -> idx 1 -> 2
    assert ("setTrackNumber", 2, midi.curfxScrollToMakeVisible) in mixer.calls


def test_shift_right_track_clamps_to_count(monkeypatch):
    flx4_state.state.shift = True
    monkeypatch.setattr(mixer, "trackNumber", lambda: 7)  # trackCount()=8 -> max 7
    flx4_jog.handle_turn(1, 0x21, 65)
    assert ("setTrackNumber", 7, midi.curfxScrollToMakeVisible) in mixer.calls


def test_zero_delta_is_handled_noop():
    assert flx4_jog.handle_turn(0, 0x21, 64) is True  # delta 0
    assert transport.calls == []
```

- [ ] **Step 2: Run, expect failure**

Run: `.venv/bin/python -m pytest tests/test_jog.py -v`
Expected: FAIL (ModuleNotFoundError: flx4_jog).

- [ ] **Step 3: Create `src/DDJ-FLX4/flx4_jog.py`:**

```python
"""Jog wheels: left (deck 0) scrubs/seeks the song; right (deck 1) rides the
selected mixer track volume (Shift+turn switches track)."""
import transport
import mixer
import midi

import flx4_map as m
from flx4_state import state


class _JogState:
    def __init__(self):
        self.touched = {0: False, 1: False}


jog = _JogState()


def _clamp(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def handle_touch(channel, is_on):
    if channel in jog.touched:
        jog.touched[channel] = is_on
        return True
    return False


def handle_turn(channel, cc, value):
    delta = m.jog_delta(value)
    if delta == 0:
        return True
    if channel == 0:
        return _scrub(cc, delta)
    if channel == 1:
        return _ride(delta)
    return False


def _scrub(cc, delta):
    step = m.SCRUB_STEP if (0, cc) in m.JOG_PLATTER else m.SEEK_STEP
    if state.shift:
        step *= m.FAST_FACTOR
    pos = _clamp(transport.getSongPos() + delta * step, 0.0, 1.0)
    transport.setSongPos(pos)
    return True


def _ride(delta):
    idx = mixer.trackNumber()
    if state.shift:
        step = 1 if delta > 0 else -1
        new = _clamp(idx + step, 1, mixer.trackCount() - 1)
        mixer.setTrackNumber(new, midi.curfxScrollToMakeVisible)
        return True
    vol = _clamp(mixer.getTrackVolume(idx) + delta * m.VOL_STEP, 0.0, 1.0)
    mixer.setTrackVolume(idx, vol, midi.PIM_FollowGlobal)
    return True
```

- [ ] **Step 4: Run the jog tests**

Run: `.venv/bin/python -m pytest tests/test_jog.py -v`
Expected: 10 passed.

- [ ] **Step 5: Commit**

```bash
cd /home/crom/Development/ddj-flx4-flstudio
git add src/DDJ-FLX4/flx4_jog.py tests/test_jog.py
git commit -m "feat: add jog module (scrub/seek + ride mixer volume)"
```

---

## Task 4: Wire jog routing into dispatch; retire old handle_jog

**Files:**
- Modify: `src/DDJ-FLX4/device_DDJFLX4.py`
- Modify: `src/DDJ-FLX4/flx4_transport.py` (remove `handle_jog`)
- Modify: `tests/test_transport.py` (remove jog test)
- Modify: `tests/test_dispatch.py` (update jog routing test)

- [ ] **Step 1: Update `tests/test_dispatch.py`.** Replace `test_cc_routes_to_jog` with:

```python
def test_cc_routes_to_jog_turn():
    e = FakeEvent(m.CC | 0, 0x21, 65)   # left ring forward
    dev.handle_midi(e)
    assert e.handled is True
    # routed to flx4_jog -> setSongPos, not the old FPT_Jog
    assert any(c[0] == "setSongPos" for c in transport.calls)


def test_note_routes_to_jog_touch():
    e = FakeEvent(m.NOTE_ON | 0, 0x36, 127)   # left jog touch on
    dev.handle_midi(e)
    assert e.handled is True
    import flx4_jog
    assert flx4_jog.jog.touched[0] is True
```

- [ ] **Step 2: Update `tests/test_transport.py`.** Delete the entire `test_jog_forward_and_back` function (jog now lives in `flx4_jog`). Leave all other transport tests unchanged.

- [ ] **Step 3: Run, expect failures**

Run: `.venv/bin/python -m pytest tests/test_dispatch.py -v`
Expected: FAIL (new jog-touch routing not wired; `handle_midi` doesn't route NOTE 0x36 or CC 0x21 to flx4_jog yet).

- [ ] **Step 4: Edit `src/DDJ-FLX4/device_DDJFLX4.py`.** Add the import with the others:

```python
import flx4_jog
```

Replace the body of `handle_midi`'s routing block with (note the added JOG_TOUCH note case and the JOG_TURN CC case replacing the old JOG/handle_jog):

```python
    if t in (m.NOTE_ON, m.NOTE_OFF):
        is_on = (t == m.NOTE_ON) and d2 > 0
        if (ch, d1) in m.PADS:
            handled = flx4_pads.handle(ch, d1, d2, is_on)
        elif (ch, d1) in m.JOG_TOUCH:
            handled = flx4_jog.handle_touch(ch, is_on)
        elif (ch, d1) in m.TRANSPORT:
            handled = flx4_transport.handle_note(ch, d1, is_on)
    elif t == m.CC:
        if (ch, d1) in m.JOG_TURN:
            handled = flx4_jog.handle_turn(ch, d1, d2)
        else:
            handled = flx4_mixer.handle_cc(ch, d1, d2)
```

- [ ] **Step 5: Edit `src/DDJ-FLX4/flx4_transport.py`.** Delete the entire `handle_jog` function (it is superseded by `flx4_jog`). Leave `handle_note` unchanged. The `import midi` and `from flx4_state import state` stay (still used by `handle_note`).

- [ ] **Step 6: Run the full suite**

Run: `.venv/bin/python -m pytest -v`
Expected: ALL pass (dispatch jog tests green; no references to removed `handle_jog` or `m.JOG`).

- [ ] **Step 7: Grep for stragglers**

Run: `grep -rn "handle_jog\|m\.JOG\b\|FPT_Jog" src/ tests/`
Expected: no matches for `handle_jog`, the bare `m.JOG` dict, or `FPT_Jog` (the old jog path is fully retired). `JOG_TOUCH`/`JOG_TURN`/`JOG_RING`/`JOG_PLATTER` matches are fine.

- [ ] **Step 8: Commit**

```bash
cd /home/crom/Development/ddj-flx4-flstudio
git add src/DDJ-FLX4/device_DDJFLX4.py src/DDJ-FLX4/flx4_transport.py tests/test_dispatch.py tests/test_transport.py
git commit -m "feat: route jog wheels to scrub/volume module; retire old jog path"
```

---

## Task 5: Update INSTALL/README jog docs

**Files:**
- Modify: `src/DDJ-FLX4/INSTALL.md`, `README.md`

- [ ] **Step 1:** In both files, update the jog-wheel row(s) of the mapping table to describe the new behavior:
  - Left jog wheel: scrub/seek the song playhead (outer edge = coarse seek, platter = fine scrub, Shift = fast).
  - Right jog wheel: ride the selected mixer track's volume; Shift+turn switches selected track.
  Keep the "verify on-device with LOG_MIDI" note. Mention that audible turntable-style scrub is a planned follow-up.

- [ ] **Step 2: Commit**

```bash
cd /home/crom/Development/ddj-flx4-flstudio
git add src/DDJ-FLX4/INSTALL.md README.md
git commit -m "docs: document jog-wheel scrub and volume-ride mapping"
```

---

## Self-Review Notes

- **Spec coverage:** offset-64 decode fix → Task 2; jog address maps → Task 2; flx4_jog scrub/seek + ride/switch → Task 3; dispatch routing + retire old path → Task 4; stub surface → Task 1; docs → Task 5. All covered.
- **Type consistency:** `handle_touch(channel, is_on)`, `handle_turn(channel, cc, value)`, `_scrub(cc, delta)`, `_ride(delta)`, `_clamp(x, lo, hi)`, `jog.touched` dict — used identically in module, tests, and dispatch. Stub signatures (`getSongPos`, `setSongPos`, `getTrackVolume`, `setTrackVolume` w/ pickup, `setTrackNumber`, `trackCount`) match call sites. `midi.PIM_FollowGlobal` / `midi.curfxScrollToMakeVisible` defined in stub (Task 1) and real `midi` in FL.
- **Cross-task ordering:** Task 2 intentionally leaves two old tests red until Task 4 repairs them (called out in Task 2 Step 5). Tasks must run in order 1→5.
```
