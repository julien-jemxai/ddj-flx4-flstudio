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


def test_jog_delta_is_offset_64():
    # FLX4 jog is centered at 64 (offset-64), NOT two's-complement.
    assert m.jog_delta(64) == 0
    assert m.jog_delta(65) == 1
    assert m.jog_delta(63) == -1
    assert m.jog_delta(127) == 63
    assert m.jog_delta(1) == -63


def test_jog_maps_present():
    assert m.JOG_TOUCH == {(0, 0x36): 0, (1, 0x36): 1}
    assert (0, 0x21) in m.JOG_RING and (1, 0x21) in m.JOG_RING
    assert (0, 0x22) in m.JOG_PLATTER and (0, 0x23) in m.JOG_PLATTER
    assert (0, 0x21) in m.JOG_TURN and (0, 0x22) in m.JOG_TURN
    assert m.SCRUB_STEP < m.SEEK_STEP and m.FAST_FACTOR > 1


def test_lookups_have_expected_sizes():
    assert len(m.PADS) == 16
    assert "play" in m.TRANSPORT.values()
    assert m.LED_PLAY in m.PADS or isinstance(m.LED_PLAY, tuple)
