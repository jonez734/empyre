"""The Iron Works shop loop on a real pty: F1 shows help and keeps X; ? shows help; X leaves."""

import pathlib

import pytest

from .ptyharness import require_screen

SRC = pathlib.Path(__file__).resolve().parents[1]
BBS = SRC.parent.parent / "bbsengine6" / "py" / "src"
DRIVER = pathlib.Path(__file__).resolve().parent / "drive_ironworks.py"
F1 = "\x1bOP"


def _start(Screen):
    body = f"import sys; sys.path[:0]={[str(SRC), str(BBS)]!r}\nexec(open({str(DRIVER)!r}).read())\n"
    s = Screen(body, timeout=20)
    assert s.wait_for("ironworks [", seconds=15), s.text()
    return s


def test_the_prompt_lists_x_to_leave():
    Screen = require_screen()
    s = _start(Screen)
    try:
        assert "(X)" in s.text(), s.text()
    finally:
        s.close()


def test_f1_shows_help_and_keeps_x_to_leave():
    Screen = require_screen()
    s = _start(Screen)
    try:
        s.key(F1)
        assert s.wait_for("Welcome to the Iron Works", seconds=5), s.text()
        assert s.wait_for("ironworks [", seconds=5), s.text()
        assert "(X)" in s.text(), "F1 must redraw the prompt with (X)"
        s.type("X")
        assert s.wait_for("RESULT: left the shop", seconds=8), s.text()
    finally:
        s.close()


def test_question_mark_shows_help_and_keeps_x_to_leave():
    Screen = require_screen()
    s = _start(Screen)
    try:
        s.type("?")
        assert s.wait_for("Welcome to the Iron Works", seconds=5), s.text()
        s.type("X")
        assert s.wait_for("RESULT: left the shop", seconds=8), s.text()
    finally:
        s.close()
