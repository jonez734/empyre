"""The empyre main menu, driven on a real pty. Pins today's behaviour before the menu is converted.

The database, session, player and module dispatch are stubbed inside the child process (src/tests/drive_main.py
is the driver), so these tests exercise the menu loop itself: what is shown, which keys dispatch, and exit.
"""

import pathlib

import pytest

from .ptyharness import require_screen

DRIVER = pathlib.Path(__file__).resolve().parent / "drive_main.py"
SRC = pathlib.Path(__file__).resolve().parents[1]
BBS = SRC.parent.parent / "bbsengine6" / "py" / "src"


def _start(Screen):
    body = (
        f"import sys; sys.path[:0]={[str(SRC), str(BBS)]!r}\n"
        f"exec(open({str(DRIVER)!r}).read())\n"
    )
    s = Screen(body, timeout=20)
    assert s.wait_for("Your command", seconds=15), s.text()
    return s


EXPECTED_ROWS = [
    "[I]  Instructions",
    "[M]  Maintenance",
    "[N]  News",
    "[L]  List Players",
    "[P]  Play Empyre",
    "[T]  Town Activities",
    "[Y]  Your Status",
    "[Q] Quit",
]


def test_main_menu_lists_every_option():
    Screen = require_screen()
    s = _start(Screen)
    try:
        for row in EXPECTED_ROWS:
            assert s.find(row) is not None, f"missing {row!r}:\n{s.text()}"
    finally:
        s.child.terminate(force=True)


def test_q_quits_the_menu():
    Screen = require_screen()
    s = _start(Screen)
    s.type("Q")
    s.wait_exit(10)


def test_a_menu_key_dispatches_its_module():
    Screen = require_screen()
    s = _start(Screen)
    s.type("Y")
    assert s.wait_for("ran playerstatus", seconds=5), s.text()
    s.type("Q")
    s.wait_exit(10)


@pytest.mark.parametrize("key,module", [("I", "instructions"), ("N", "shownews"), ("T", "town")])
def test_each_key_dispatches_its_module(key, module):
    Screen = require_screen()
    s = _start(Screen)
    s.type(key)
    assert s.wait_for(f"ran {module}", seconds=5), s.text()
    s.type("Q")
    s.wait_exit(10)


def test_rows_keep_their_key_and_label_colours():
    """Pins the SGR bytes the menu draws today: the key [I] and the label text after it."""
    Screen = require_screen()
    s = _start(Screen)
    try:
        raw = bytes(s.raw).decode("utf-8", "replace")
        i = raw.find("[I]")
        assert i != -1
        before = raw[max(0, i - 80):i]
        after = raw[i:i + 60]
        assert "38;2;255;255;255" in before and "48;2;152;152;152" in before, repr(before)
        assert "38;2;0;204;85" in after, repr(after)
    finally:
        s.child.terminate(force=True)
