import flx4_state


def test_defaults():
    s = flx4_state.State()
    assert s.active_deck == 0
    assert s.pad_bank == 0
    assert s.shift is False


def test_module_singleton_exists():
    assert isinstance(flx4_state.state, flx4_state.State)
