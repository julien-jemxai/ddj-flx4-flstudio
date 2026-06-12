"""Runtime state that MIDI alone doesn't convey."""


class State:
    def __init__(self):
        self.active_deck = 0
        self.pad_bank = 0
        self.shift = False


# Single shared instance imported by the behavior modules.
state = State()
