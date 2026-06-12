import transport
import midi
import flx4_state
import flx4_transport


def setup_function():
    flx4_state.state.shift = False


def test_play_starts_transport():
    assert flx4_transport.handle_note(channel=0, note=0x0B, is_on=True) is True
    assert transport.calls == [("globalTransport", midi.FPT_Play, 1)]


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
