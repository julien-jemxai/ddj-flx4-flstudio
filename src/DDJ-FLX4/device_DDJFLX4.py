# name=DDJ-FLX4
"""FL Studio device script entry point for the Pioneer DDJ-FLX4.

Set LOG_MIDI = True, open View > Script output, and wiggle each control to read
its raw status/data1/data2. Use those to confirm src/DDJ-FLX4/flx4_map.py."""
import traceback
import device

import flx4_map as m
import flx4_pads
import flx4_mixer
import flx4_transport
import flx4_feedback

LOG_MIDI = False


def handle_midi(event):
    status, d1, d2 = event.status, event.data1, event.data2
    if LOG_MIDI:
        print("FLX4 MIDI: status=%02X data1=%02X data2=%02X" % (status, d1, d2))

    t = m.msg_type(status)
    ch = m.msg_channel(status)
    handled = False

    if t in (m.NOTE_ON, m.NOTE_OFF):
        is_on = (t == m.NOTE_ON) and d2 > 0
        if (ch, d1) in m.PADS:
            handled = flx4_pads.handle(ch, d1, d2, is_on)
        elif (ch, d1) in m.TRANSPORT:
            handled = flx4_transport.handle_note(ch, d1, is_on)
    elif t == m.CC:
        if (ch, d1) in m.JOG_TURN:
            handled = flx4_transport.handle_jog(ch, d1, d2)
        else:
            handled = flx4_mixer.handle_cc(ch, d1, d2)

    event.handled = bool(handled)


# --- FL Studio callbacks ----------------------------------------------------
def OnInit():
    print("DDJ-FLX4 script loaded. assigned=%s" % device.isAssigned())


def OnDeInit():
    pass


def OnMidiMsg(event):
    try:
        handle_midi(event)
    except Exception:
        print("DDJ-FLX4 OnMidiMsg error:")
        traceback.print_exc()


def OnRefresh(flags):
    try:
        flx4_feedback.update(flags)
    except Exception:
        print("DDJ-FLX4 OnRefresh error:")
        traceback.print_exc()


def OnUpdateBeatIndicator(value):
    try:
        flx4_feedback.beat(value)
    except Exception:
        print("DDJ-FLX4 OnUpdateBeatIndicator error:")
        traceback.print_exc()
