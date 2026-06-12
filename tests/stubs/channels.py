calls = []

def midiNoteOn(indexGlobal, note, velocity, channel=0):
    calls.append(("midiNoteOn", indexGlobal, note, velocity, channel))

def setChannelPitch(index, value, mode=0):
    calls.append(("setChannelPitch", index, value, mode))

def selectedChannel():
    return 0
