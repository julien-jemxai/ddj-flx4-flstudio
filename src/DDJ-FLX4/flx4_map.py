"""DDJ-FLX4 MIDI map. Keys are (channel, data1) tuples.
Channel convention (confirmed: Mixxx Pioneer-DDJ-FLX4.midi.xml / Pioneer official MIDI message list):
  ch 0 = deck 1 (status 0x90/0xB0)
  ch 1 = deck 2 (status 0x91/0xB1)
  ch 6 = mixer/master section (status 0x96/0xB6) — filter knobs AND crossfader
  ch 7 = deck 1 performance pads hot-cue mode (status 0x97) — see PADS note below
  ch 9 = deck 2 performance pads hot-cue mode (status 0x99) — see PADS note below
Values marked '# verify on-device' are still provisional; use LOG_MIDI mode on-device
to confirm before shipping."""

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
    """0..127 -> -1.0..~1.0 centered at 64 (max 63/64 at value 127; channel pitch)."""
    return (value - 64) / 64.0


def jog_delta(value):
    """FLX4 jog is offset-64: center 64, >64 forward, <64 reverse."""
    return value - 64


# --- FPC note targets for the 16 pads ---------------------------------------
# FPC's 16 pads listen on these MIDI notes by default (notes 36..51) — fixed by FPC.
FPC_NOTES = [
    36, 37, 38, 39, 40, 41, 42, 43,
    44, 45, 46, 47, 48, 49, 50, 51,
]

# --- control lookups (channel, data1) -> meaning ----------------------------
# 16 performance pads (hot-cue mode).
# Pads are mapped to the official channels per Mixxx Pioneer-DDJ-FLX4.midi.xml and
# the Pioneer MIDI message list: deck 1 pads on ch 7 (status 0x97, notes 0x00..0x07)
# and deck 2 pads on ch 9 (status 0x99, notes 0x00..0x07).
# Confirm exact notes on-device with LOG_MIDI before shipping.
PADS = {}
for _i in range(8):
    PADS[(7, _i)] = _i          # deck 1 hot-cue pads (status 0x97) -> pad index 0..7   # verify on-device
    PADS[(9, _i)] = _i + 8      # deck 2 hot-cue pads (status 0x99) -> pad index 8..15  # verify on-device

# Channel faders -> mixer track offset from the selected track
FADERS = {
    (0, 0x13): 0,   # deck 1 channel fader -> selected track       # confirmed: Mixxx XML (0xB0/0x13 MSB)
    (1, 0x13): 1,   # deck 2 channel fader -> selected track + 1   # confirmed: Mixxx XML (0xB1/0x13 MSB)
}

# Knobs -> focused-plugin parameter index (EQ Hi/Mid/Low, Color, Trim, crossfader)
# Color/Filter knobs are on the MIXER channel (ch 6 / 0xB6), not the deck channels.
# Deck 1 filter: 0xB6/0x17; Deck 2 filter: 0xB6/0x18 (confirmed: Mixxx XML).
# Only deck 1 filter is mapped here (index 3); add deck 2 filter as (6, 0x18): 3
# if/when deck 2 knobs are wired up in the mixer handler.
KNOBS = {
    (0, 0x07): 0,   # deck 1 EQ Hi                              # confirmed: Mixxx XML (0xB0/0x07 MSB)
    (0, 0x0B): 1,   # deck 1 EQ Mid                             # confirmed: Mixxx XML (0xB0/0x0B MSB)
    (0, 0x0F): 2,   # deck 1 EQ Low                             # confirmed: Mixxx XML (0xB0/0x0F MSB)
    (6, 0x17): 3,   # deck 1 Color/Filter (mixer ch, 0xB6/0x17) # corrected: was (0,0x18); Mixxx XML
    (0, 0x04): 4,   # deck 1 Trim/Pregain                       # confirmed: Mixxx XML (0xB0/0x04 MSB)
    (6, 0x1F): 5,   # crossfader (mixer ch, 0xB6/0x1F)          # confirmed: Mixxx XML
}

# Tempo faders -> channel pitch, per deck
TEMPO = {
    (0, 0x00): 0,   # deck 1 tempo fader  # confirmed: Mixxx XML (0xB0/0x00 MSB)
    (1, 0x00): 1,   # deck 2 tempo fader  # confirmed: Mixxx XML (0xB1/0x00 MSB)
}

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

# Transport / button notes -> action name
TRANSPORT = {
    (0, 0x0B): "play",   # confirmed: Mixxx XML (0x90/0x0B)
    (0, 0x0C): "cue",    # confirmed: Mixxx XML (0x90/0x0C)
    (0, 0x58): "sync",   # confirmed: Mixxx XML (0x90/0x58) -> metronome toggle
    (0, 0x4D): "loop",   # confirmed: Mixxx XML (0x90/0x4D "Reloop/Exit")
    (0, 0x3F): "shift",  # confirmed: Mixxx XML (0x90/0x3F) — held modifier
}

# LED output targets (channel, note) — controller echoes the same note used for input
LED_PLAY = (0, 0x0B)   # confirmed: Mixxx XML — play button LED same note as input
LED_LOOP = (0, 0x4D)   # confirmed: Mixxx XML — reloop/exit button LED same note as input
