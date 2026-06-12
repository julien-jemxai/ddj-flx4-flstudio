import device
import transport
import flx4_map as m
import flx4_feedback


def _packed(channel, note, velocity):
    status = m.NOTE_ON | channel
    return status | (note << 8) | (velocity << 16)


def test_update_lights_play_when_playing(monkeypatch):
    monkeypatch.setattr(transport, "isPlaying", lambda: True)
    flx4_feedback.update(0)
    ch, note = m.LED_PLAY
    assert ("midiOutMsg", _packed(ch, note, 127)) in device.calls


def test_update_clears_play_when_stopped(monkeypatch):
    monkeypatch.setattr(transport, "isPlaying", lambda: False)
    flx4_feedback.update(0)
    ch, note = m.LED_PLAY
    assert ("midiOutMsg", _packed(ch, note, 0)) in device.calls


def test_beat_downbeat_pulses(monkeypatch):
    monkeypatch.setattr(transport, "isPlaying", lambda: True)
    flx4_feedback.beat(1)   # 1 = bar downbeat in FL
    assert device.calls  # at least one LED message emitted
