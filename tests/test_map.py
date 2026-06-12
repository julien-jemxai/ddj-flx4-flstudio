import flx4_map as m


def test_msg_type_and_channel_split_status():
    assert m.msg_type(0x96) == m.NOTE_ON
    assert m.msg_channel(0x96) == 6
    assert m.msg_type(0xB1) == m.CC
    assert m.msg_channel(0xB1) == 1


def test_cc_to_unit_spans_zero_to_one():
    assert m.cc_to_unit(0) == 0.0
    assert m.cc_to_unit(127) == 1.0


def test_cc_to_pitch_is_centered():
    assert m.cc_to_pitch(64) == 0.0
    assert m.cc_to_pitch(0) == -1.0


def test_jog_delta_signs_forward_and_back():
    assert m.jog_delta(1) == 1
    assert m.jog_delta(127) == -1


def test_lookups_have_expected_sizes():
    assert len(m.PADS) == 16
    assert "play" in m.TRANSPORT.values()
    assert m.LED_PLAY in m.PADS or isinstance(m.LED_PLAY, tuple)
