"""Import bbsengine6's pty harness (py/tests/_pty_screen.py) for empyre's terminal tests.

The harness is test support, not a package, so it is loaded from the bbsengine6 checkout
next to this repo. Tests that need it skip, with the reason, when it or pexpect/pyte is missing.
"""

import sys
from pathlib import Path

import pytest

_HARNESS_DIR = Path(__file__).resolve().parents[3] / "bbsengine6" / "py" / "tests"
if str(_HARNESS_DIR) not in sys.path and _HARNESS_DIR.is_dir():
    sys.path.insert(0, str(_HARNESS_DIR))

try:
    from _pty_screen import Screen  # noqa: F401
except ImportError as exc:  # pexpect or pyte missing, or the checkout is absent
    Screen = None
    _IMPORT_ERROR = str(exc)
else:
    _IMPORT_ERROR = None


def require_screen():
    if Screen is None:
        pytest.skip(f"pty harness unavailable: {_IMPORT_ERROR}")
    return Screen
