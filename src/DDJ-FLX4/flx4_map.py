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
    """0..127 -> -1.0..~1.0 centered at 64 (max 63/64 at value 127; channel pitch)."""
    return (value - 64) / 64.0


def jog_delta(value):
    """Relative encoder 2's-complement -> signed delta."""
    return value if value < 64 else value - 128


# --- FPC note targets for the 16 pads ---------------------------------------
# FPC's 16 pads listen on these MIDI notes by default (notes 36..51) — fixed by FPC.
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
