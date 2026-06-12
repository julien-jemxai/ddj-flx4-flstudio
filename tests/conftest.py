import os
import sys
import importlib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUBS = os.path.join(ROOT, "tests", "stubs")
SRC = os.path.join(ROOT, "src", "DDJ-FLX4")

# Insert SRC first, then STUBS, so STUBS sits at sys.path[0] and shadows
# any same-named module (the FL API names) during tests.
if SRC not in sys.path:
    sys.path.insert(0, SRC)
if STUBS not in sys.path:
    sys.path.insert(0, STUBS)

STUB_MODULES = ["device", "transport", "mixer", "channels", "plugins", "ui", "general", "midi"]


@pytest.fixture(autouse=True)
def reset_stub_calls():
    """Clear every stub's recorded calls before each test."""
    for name in STUB_MODULES:
        mod = importlib.import_module(name)
        if hasattr(mod, "calls"):
            mod.calls.clear()
    yield
