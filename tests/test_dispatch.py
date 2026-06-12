import channels
import mixer
import transport
import midi
import flx4_map as m
import device_DDJFLX4 as dev


class FakeEvent:
    def __init__(self, status, data1, data2):
        self.status = status
        self.data1 = data1
        self.data2 = data2
        self.handled = False


def test_note_on_routes_to_pads():
    e = FakeEvent(m.NOTE_ON | 7, 0x05, 100)
    dev.handle_midi(e)
    assert e.handled is True
    assert channels.calls[0][0] == "midiNoteOn"


def test_note_on_routes_to_transport():
    e = FakeEvent(m.NOTE_ON | 0, 0x0B, 100)   # play
    dev.handle_midi(e)
    assert e.handled is True
    assert transport.calls == [("globalTransport", midi.FPT_Play, 1)]


def test_cc_routes_to_mixer():
    e = FakeEvent(m.CC | 0, 0x13, 127)        # deck 1 channel fader
    dev.handle_midi(e)
    assert e.handled is True
    assert mixer.calls == [("setTrackVolume", 1, 1.0)]


def test_cc_routes_to_jog():
    e = FakeEvent(m.CC | 0, 0x21, 1)
    dev.handle_midi(e)
    assert e.handled is True
    assert transport.calls == [("globalTransport", midi.FPT_Jog, 1)]


def test_note_on_zero_velocity_is_treated_as_off():
    e = FakeEvent(m.NOTE_ON | 9, 0x00, 0)     # deck 2 pad 0, release
    dev.handle_midi(e)
    assert channels.calls == [("midiNoteOn", 0, m.FPC_NOTES[8], 0, 0)]


def test_unmapped_event_left_unhandled():
    e = FakeEvent(m.CC | 5, 0x77, 64)
    dev.handle_midi(e)
    assert e.handled is False


def test_onmidimsg_swallows_handler_exceptions(monkeypatch):
    import flx4_mixer
    def boom(*a, **k):
        raise RuntimeError("simulated FL API failure")
    monkeypatch.setattr(flx4_mixer, "handle_cc", boom)
    e = FakeEvent(m.CC | 0, 0x07, 100)  # a knob CC -> would hit mixer.handle_cc
    # Must NOT raise:
    dev.OnMidiMsg(e)


def test_onrefresh_swallows_exceptions(monkeypatch):
    import flx4_feedback
    def boom(*a, **k):
        raise RuntimeError("simulated FL API failure")
    monkeypatch.setattr(flx4_feedback, "update", boom)
    dev.OnRefresh(0)  # must not raise


def test_onbeat_swallows_exceptions(monkeypatch):
    import flx4_feedback
    def boom(*a, **k):
        raise RuntimeError("simulated FL API failure")
    monkeypatch.setattr(flx4_feedback, "beat", boom)
    dev.OnUpdateBeatIndicator(1)  # must not raise
