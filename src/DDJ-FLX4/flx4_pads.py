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
