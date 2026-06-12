calls = []
_playing = False

def start():
    calls.append(("start",))

def stop():
    calls.append(("stop",))

def record():
    calls.append(("record",))

def setLoopMode():
    calls.append(("setLoopMode",))

def globalTransport(command, value):
    calls.append(("globalTransport", command, value))

def isPlaying():
    return _playing
