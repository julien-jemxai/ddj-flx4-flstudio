calls = []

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
    return False


def getSongPos(mode=-1):
    return 0.0


def setSongPos(position, mode=-1):
    calls.append(("setSongPos", position))
