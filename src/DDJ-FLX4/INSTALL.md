# DDJ-FLX4 FL Studio Device Script — Windows Installation Guide

**Requirements:** FL Studio 20.7 or newer. Python is embedded in FL Studio — nothing extra to install.

---

## 1. Install the driver (if needed)

The DDJ-FLX4 sends standard MIDI over USB and usually appears in FL Studio without any additional driver. If FL Studio does not list the DDJ-FLX4 as a MIDI device, install Pioneer's DDJ-FLX4 driver from the Pioneer DJ support site. You do **not** need rekordbox or Serato — the small standalone driver is sufficient. This script is MIDI-only; no ASIO audio routing is involved.

## 2. Copy the script folder

Copy the entire `DDJ-FLX4` folder (the one containing `device_DDJFLX4.py`) to FL Studio's hardware scripts directory:

```
%USERPROFILE%\Documents\Image-Line\FL Studio\Settings\Hardware\
```

After copying, the path should look like:

```
...\Hardware\DDJ-FLX4\device_DDJFLX4.py
```

## 3. Connect the controller

Power on the DDJ-FLX4 and connect it via USB. On most units MIDI is active as soon as the controller is powered — no special button combination is required. If your unit does not emit MIDI, consult the "DDJ-FLX4 MIDI Message List" on the Pioneer DJ support site for any unit-specific activation note.

## 4. Configure FL Studio MIDI Settings

1. Open **Options > MIDI Settings**.
2. In the **Input** list, enable the DDJ-FLX4 MIDI port (check the checkbox to the left).
3. With that input selected, set **Controller type** to **DDJ-FLX4** (this script).
4. In the **Output** list, enable the DDJ-FLX4 MIDI output port.
5. Assign the **same Port number** to both the input and the output. This is required for LED feedback (the Play button LED reflects playback state).
6. Click **OK** / close the dialog.

Restart FL Studio if the DDJ-FLX4 entry does not appear in the controller list.

## 5. Verify the script loaded

Open **View > Script output** (or the MIDI script console). After the controller connects you should see:

```
DDJ-FLX4 script loaded. assigned=True
```

`assigned=False` means the Port number was not set on both input and output, or the port assignment does not match — revisit step 4.

---

## 6. Verify control numbers on your unit (recommended)

The MIDI control numbers in `flx4_map.py` were reconciled from the community Mixxx mapping and the Pioneer MIDI message list. They have **not been confirmed on every physical unit**, so verifying them on your controller before a session is strongly recommended.

**To enable MIDI logging:**

1. Open `device_DDJFLX4.py` and change line 14 from:
   ```python
   LOG_MIDI = False
   ```
   to:
   ```python
   LOG_MIDI = True
   ```
2. Reload the script in FL Studio (disable and re-enable the controller in MIDI Settings, or restart FL Studio).
3. Open **View > Script output**.
4. Wiggle each physical control one at a time. Each movement prints a line like:
   ```
   FLX4 MIDI: status=B0 data1=13 data2=40
   ```
5. Compare `status` (high nibble = message type, low nibble = channel) and `data1` against the tables in `flx4_map.py`. If a control produces a different `status`/`data1` than expected, update the corresponding entry in `flx4_map.py`.
6. Set `LOG_MIDI = False` again when done.

**Pads specifically:** If the performance pads do not trigger FPC notes, switch the pads on the controller to **hot-cue mode** (press the Hot Cue pad-mode button), then check the log. The script expects deck 1 pads on channel 7 (`status 0x97`) and deck 2 pads on channel 9 (`status 0x99`), notes `0x00–0x07`. Any mismatch here is the first thing to investigate.

---

## Control mapping reference

### Performance pads (hot-cue mode)

| Controller | MIDI | FL Studio target |
|---|---|---|
| Deck 1 pads 1–8 | ch 7, notes 0x00–0x07 | FPC pads 1–8 (notes 36–43) |
| Deck 2 pads 1–8 | ch 9, notes 0x00–0x07 | FPC pads 9–16 (notes 44–51) |

If no FPC is open, pad hits fall back to notes on the selected Channel Rack instrument.

### Faders and knobs

| Control | MIDI | FL Studio target |
|---|---|---|
| Deck 1 channel fader | ch 0, CC 0x13 | Volume — selected mixer track |
| Deck 2 channel fader | ch 1, CC 0x13 | Volume — next mixer track |
| Deck 1 EQ Hi | ch 0, CC 0x07 | Focused plugin param 0 |
| Deck 1 EQ Mid | ch 0, CC 0x0B | Focused plugin param 1 |
| Deck 1 EQ Low | ch 0, CC 0x0F | Focused plugin param 2 |
| Deck 1 Color/Filter | ch 6, CC 0x17 | Focused plugin param 3 |
| Deck 1 Trim/Pregain | ch 0, CC 0x04 | Focused plugin param 4 |
| Crossfader | ch 6, CC 0x1F | Focused plugin param 5 |

### Tempo faders

| Control | MIDI | FL Studio target |
|---|---|---|
| Deck 1 tempo fader | ch 0, CC 0x00 | Pitch — selected channel |
| Deck 2 tempo fader | ch 1, CC 0x00 | Pitch — deck 2 channel |

### Transport buttons

| Button | Action |
|---|---|
| Play | Play / Pause |
| Shift + Play | Record |
| Cue | Stop |
| Sync | Metronome toggle |
| Loop (Reloop/Exit) | Loop mode |
| Shift (held) | Modifier for Shift+Play |

### Jog wheels

The outer rubber side-strip of each jog wheel scrubs the FL Studio playhead (deck 1: ch 0, CC 0x21; deck 2: ch 1, CC 0x21). The platter surface is not mapped by default.

### LED feedback

The **Play button** LED mirrors FL Studio's playback state. Both input and output must share the same Port number (step 4) for this to work.

---

## Troubleshooting

| Symptom | Check |
|---|---|
| DDJ-FLX4 not listed in MIDI Settings | Install the Pioneer DDJ-FLX4 driver; reconnect USB |
| `assigned=False` in script output | Input and output ports must have the same Port number |
| Pads do nothing | Confirm hot-cue pad mode is active; run LOG_MIDI to verify channel/note |
| Knobs or faders do nothing | Run LOG_MIDI; compare status+data1 to `flx4_map.py` KNOBS/FADERS tables |
| Play LED does not light | Output port not enabled or Port number mismatch |
