import importlib


def test_stub_modules_import_and_record():
    device = importlib.import_module("device")
    device.midiOutMsg(0x123)
    assert device.calls == [("midiOutMsg", 0x123)]


def test_reset_fixture_clears_between_tests():
    import mixer
    assert mixer.calls == []
    mixer.setTrackVolume(1, 0.5)
    assert mixer.calls == [("setTrackVolume", 1, 0.5)]


def test_new_stub_surface_exists():
    import transport, mixer, midi
    assert transport.getSongPos() == 0.0
    transport.setSongPos(0.25)
    assert ("setSongPos", 0.25) in transport.calls
    assert mixer.getTrackVolume(1) == 0.8
    mixer.setTrackVolume(1, 0.5, midi.PIM_FollowGlobal)
    assert ("setTrackVolume", 1, 0.5, midi.PIM_FollowGlobal) in mixer.calls
    mixer.setTrackNumber(3, midi.curfxScrollToMakeVisible)
    assert ("setTrackNumber", 3, midi.curfxScrollToMakeVisible) in mixer.calls
    assert mixer.trackCount() == 8
