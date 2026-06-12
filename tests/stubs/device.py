calls = []

def midiOutMsg(message):
    calls.append(("midiOutMsg", message))

def isAssigned():
    return True
