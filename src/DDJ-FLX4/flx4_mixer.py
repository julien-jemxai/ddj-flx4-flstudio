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
