import importlib


def test_stub_modules_import_and_record():
    device = importlib.import_module("device")
    device.calls.clear()
    device.midiOutMsg(0x123)
    assert device.calls == [("midiOutMsg", 0x123)]


def test_reset_fixture_clears_between_tests():
    import mixer
    assert mixer.calls == []
    mixer.setTrackVolume(1, 0.5)
    assert mixer.calls == [("setTrackVolume", 1, 0.5)]
