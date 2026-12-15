"""The town menu, driven on a real pty. Pins today's behaviour before the menu is converted.

drive_town.py stubs the player, the bottombar and every module dispatch, so these tests exercise
the menu loop itself: what is shown, which keys dispatch, and that Q returns.
"""

import pathlib

import pytest

from .ptyharness import require_screen

SRC = pathlib.Path(__file__).resolve().parents[1]
BBS = SRC.parent.parent / "bbsengine6" / "py" / "src"
DRIVER = pathlib.Path(__file__).resolve().parent / "drive_town.py"


def _start(Screen):
    body = (
        f"import sys; sys.path[:0]={[str(SRC), str(BBS)]!r}\n"
        f"exec(open({str(DRIVER)!r}).read())\n"
    )
    s = Screen(body, timeout=20)
    assert s.wait_for("town [", seconds=15), s.text()
    return s


EXPECTED_ROWS = [
    "[C] Cyclone's Natural Disaster Bank",
    "[L] Lucifer's Den",
    "[P] Soldier Promotion to Noble",
    "[R] Realtor's Advice",
    "[T] Change Tax Rate",
    "[E] Train Serfs to Soldiers",
    "[Y] Your Status",
    "[X] Exit Town",
]


def test_town_menu_lists_every_option_and_the_return_row():
    Screen = require_screen()
    s = _start(Screen)
    try:
        for row in EXPECTED_ROWS:
            assert s.find(row) is not None, f"missing {row!r}:\n{s.text()}"
    finally:
        s.child.terminate(force=True)


def test_x_returns_from_the_town_menu():
    Screen = require_screen()
    s = _start(Screen)
    s.type("X")
    s.wait_exit(10)


def test_y_dispatches_your_status():
    Screen = require_screen()
    s = _start(Screen)
    s.type("Y")
    assert s.wait_for("ran playerstatus", seconds=5), s.text()
    s.type("Q")
    s.wait_exit(10)


@pytest.mark.parametrize("key,module", [("C", "naturaldisasterbank"), ("L", "lucifersden"),
                                        ("P", "soldierpromotion"), ("R", "realtorsadvice"),
                                        ("T", "changetaxrate"), ("E", "trainsoldiers")])
def test_each_key_dispatches_its_module(key, module):
    Screen = require_screen()
    s = _start(Screen)
    s.type(key)
    assert s.wait_for(f"ran {module}", seconds=5), s.text()
    s.type("Q")
    s.wait_exit(10)


def test_f1_in_the_town_keeps_x_to_leave():
    """KEY_F1 shows the town help and keeps the menu; the (X) exit is still offered and leaves the town."""
    Screen = require_screen()
    s = _start(Screen)
    try:
        s.key("\x1bOP")
        assert s.wait_for("[X] Exit Town", seconds=5), s.text()
        assert s.wait_for("town [", seconds=5), s.text()
        s.type("X")
        assert s.wait_for("Leaving town", seconds=8), s.text()
    finally:
        s.close()
