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
