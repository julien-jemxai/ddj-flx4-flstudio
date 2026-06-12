import channels
import flx4_map as m
import flx4_pads


def test_pad_on_sends_fpc_note_to_selected_channel():
    handled = flx4_pads.handle(channel=0, note=0x05, velocity=100, is_on=True)
    assert handled is True
    assert channels.calls == [
        ("midiNoteOn", 0, m.FPC_NOTES[5], 100, 0),
    ]


def test_pad_off_sends_zero_velocity():
    flx4_pads.handle(channel=1, note=0x00, velocity=0, is_on=False)
    # deck 2 pad 0 -> pad index 8
    assert channels.calls == [
        ("midiNoteOn", 0, m.FPC_NOTES[8], 0, 0),
    ]


def test_unmapped_note_is_not_handled():
    assert flx4_pads.handle(channel=0, note=0x7F, velocity=100, is_on=True) is False
    assert channels.calls == []
