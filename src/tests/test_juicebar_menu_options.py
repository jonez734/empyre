"""The juice bar menu is built from menu_next MenuOptions in key mode.

X is the exit, with Q as its alias. H hires mercenaries for everyone. Z (maintenance) is offered only to a sysop,
and the prompt lists the keys actually offered, so it cannot show Z to a player or hide it from a sysop.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

juicebar_mod = importlib.import_module("empyre.town.juicebar")


def test_the_juicebar_options_are_menu_next_options():
    opts = juicebar_mod.juicebar_menu_options(lambda *a, **k: None, sysop=False)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_a_player_is_offered_h_and_the_exit_only():
    opts = juicebar_mod.juicebar_menu_options(lambda *a, **k: None, sysop=False)
    assert sorted(o.letter for o in opts) == ["H", "X"]


def test_a_sysop_is_also_offered_z():
    opts = juicebar_mod.juicebar_menu_options(lambda *a, **k: None, sysop=True)
    assert sorted(o.letter for o in opts) == ["H", "X", "Z"]


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in juicebar_mod.juicebar_menu_options(lambda *a, **k: None, sysop=True)}
    assert "Q" in opts["X"].aliases
    assert "exit" in opts["X"].label.lower()


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(juicebar_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src


def test_the_prompt_is_built_from_the_offered_options():
    src = inspect.getsource(juicebar_mod.main)
    assert "[HX]" not in src, "the prompt key list must come from the options, not a literal"
