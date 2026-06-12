calls = []


def setTrackVolume(index, volume, pickupMode=None):
    if pickupMode is None:
        calls.append(("setTrackVolume", index, volume))
    else:
        calls.append(("setTrackVolume", index, volume, pickupMode))


def getTrackVolume(index, mode=0):
    return 0.8


def trackNumber():
    return 1


def setTrackNumber(trackNumber, flags=0):
    calls.append(("setTrackNumber", trackNumber, flags))


def trackCount():
    return 8
