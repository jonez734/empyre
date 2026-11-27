"""The combat menu, driven on a real pty. Pins today's behaviour before the menu is converted.

drive_combat.py stubs the opponent selection and every attack module, so these tests exercise the
combat menu loop: what is shown, which keys dispatch, ? help, and Q / 6 ceasing the fight.
"""

import pathlib

import pytest

from .ptyharness import require_screen

SRC = pathlib.Path(__file__).resolve().parents[1]
BBS = SRC.parent.parent / "bbsengine6" / "py" / "src"
DRIVER = pathlib.Path(__file__).resolve().parent / "drive_combat.py"


def _start(Screen):
    body = (
        f"import sys; sys.path[:0]={[str(SRC), str(BBS)]!r}\n"
        f"exec(open({str(DRIVER)!r}).read())\n"
    )
    s = Screen(body, timeout=20)
    assert s.wait_for("Combat Command", seconds=15), s.text()
    return s


def test_combat_menu_lists_the_five_attacks():
    Screen = require_screen()
    s = _start(Screen)
    try:
        for row in ["[1] Attack Army", "[2] Attack Palace", "[3] Attack Nobles",
                    "[4] Send Diplomat", "[5] Joust"]:
            assert s.find(row) is not None, f"missing {row!r}:\n{s.text()}"
    finally:
        s.child.terminate(force=True)


def test_q_ceases_fighting():
    Screen = require_screen()
    s = _start(Screen)
    s.type("Q")
    s.wait_exit(10)


def test_six_also_ceases_fighting():
    Screen = require_screen()
    s = _start(Screen)
    s.type("6")
    assert s.wait_for("Cease Fighting", seconds=5), s.text()
    s.wait_exit(10)


@pytest.mark.parametrize("key,module", [("1", "attackarmy"), ("2", "attackpalace"),
                                        ("3", "attacknobles"), ("4", "senddiplomat"),
                                        ("5", "joust")])
def test_each_attack_key_runs_its_module(key, module):
    Screen = require_screen()
    s = _start(Screen)
    s.type(key)
    assert s.wait_for(f"ran {module}", seconds=5), s.text()
    s.type("Q")
    s.wait_exit(10)


def test_question_mark_shows_the_help_again():
    Screen = require_screen()
    s = _start(Screen)
    s.type("?")
    assert s.wait_for("Combat Menu", seconds=5), s.text()
    s.type("Q")
    s.wait_exit(10)

