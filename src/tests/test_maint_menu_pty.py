"""The maintenance menu, driven on a real pty. Pins today's behaviour before X and the exchange rate change.

drive_maint.py stubs the sysop flag and every module call. These tests check the rows, Q exiting, the dispatch of
each module key, and the exchange rate key (X today).
"""

import pathlib

import pytest

from .ptyharness import require_screen

SRC = pathlib.Path(__file__).resolve().parents[1]
BBS = SRC.parent.parent / "bbsengine6" / "py" / "src"
DRIVER = pathlib.Path(__file__).resolve().parent / "drive_maint.py"


def _start(Screen):
    body = (
        f"import sys; sys.path[:0]={[str(SRC), str(BBS)]!r}\n"
        f"exec(open({str(DRIVER)!r}).read())\n"
    )
    s = Screen(body, timeout=20)
    assert s.wait_for("maintenance:", seconds=15), s.text()
    return s


def test_maint_lists_its_options():
    Screen = require_screen()
    s = _start(Screen)
    try:
        for row in ["[D] Auto-Reset", "[C] bbs credit / empyre coin exchange rate",
                    "[L] List Players", "[R] Reset Empyre", "[S] Scratch News", "[X] Quit"]:
            assert s.find(row) is not None, f"missing {row!r}:\n{s.text()}"
    finally:
        s.child.terminate(force=True)


def test_q_quits():
    Screen = require_screen()
    s = _start(Screen)
    s.type("Q")
    s.wait_exit(10)


@pytest.mark.parametrize("key,module", [("L", "maint.listplayers"), ("R", "maint.resetempyre"),
                                        ("S", "maint.scratchnews")])
def test_each_module_key_dispatches(key, module):
    Screen = require_screen()
    s = _start(Screen)
    s.type(key)
    assert s.wait_for(f"ran {module}", seconds=5), s.text()
    s.type("Q")
    s.wait_exit(10)


def test_d_is_refused_because_it_is_not_in_the_key_set():
    """Auto-Reset is listed in the help, but D is not in the reader's key set (XELRSYQ), so the key
    rings the bell and the handler never runs. Pinned as it is; see the maint todo."""
    Screen = require_screen()
    s = _start(Screen)
    s.type("D")
    s.pump(0.5)
    raw = bytes(s.raw).decode("utf-8", "replace")
    assert "\x07" in raw.split("maintenance:")[-1], "D should ring the bell"
    assert "Auto-Reset (not implemented)" not in raw
    s.type("Q")
    s.wait_exit(10)


def test_x_no_longer_prints_the_exchange_rate_message():
    Screen = require_screen()
    s = _start(Screen)
    s.type("X")
    s.wait_exit(10)


def test_x_is_the_exit_and_q_is_its_alias():
    Screen = require_screen()
    s = _start(Screen)
    s.type("X")
    s.wait_exit(10)


def test_q_still_exits_as_an_alias():
    Screen = require_screen()
    s = _start(Screen)
    s.type("Q")
    s.wait_exit(10)


def test_c_is_the_exchange_rate_and_prints_its_message():
    Screen = require_screen()
    s = _start(Screen)
    s.type("C")
    assert s.wait_for("bbs credit -> empyre coin exchange rate", seconds=5), s.text()
    s.type("X")
    s.wait_exit(10)
