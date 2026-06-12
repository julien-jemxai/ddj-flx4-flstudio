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
        if state.shift:
            transport.record()
        else:
            transport.globalTransport(midi.FPT_Play, 1)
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
