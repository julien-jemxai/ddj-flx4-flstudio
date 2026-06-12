import os
import sys
import importlib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUBS = os.path.join(ROOT, "tests", "stubs")
SRC = os.path.join(ROOT, "src", "DDJ-FLX4")

# Stubs first so `import mixer` etc. resolve to fakes, then the source folder.
for path in (STUBS, SRC):
    if path not in sys.path:
        sys.path.insert(0, path)

STUB_MODULES = ["device", "transport", "mixer", "channels", "plugins", "ui", "general", "midi"]


@pytest.fixture(autouse=True)
def reset_stub_calls():
    """Clear every stub's recorded calls before each test."""
    for name in STUB_MODULES:
        mod = importlib.import_module(name)
        if hasattr(mod, "calls"):
            mod.calls.clear()
    yield
