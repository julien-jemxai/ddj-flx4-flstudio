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
