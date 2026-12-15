"""The town main offers "?" as a listed option, answers KEY_F1 with the same help, and shows F1=Help on the bottom bar.

Built from bbsengine6's help_keys: the town supplies only its own help callback (townhelp). Help is read-only: it runs no
town option and changes no player state.
"""

import importlib
import inspect
from unittest.mock import MagicMock, patch

import pytest
from bbsengine6.menu_next import MenuOption

town_mod = importlib.import_module("empyre.town.main")
help_keys = importlib.import_module("bbsengine6.help_keys")


@pytest.mark.unit
def test_question_mark_is_a_listed_town_option():
    opts = {o.letter: o for o in town_mod.town_menu_options(lambda *a, **k: None)}
    assert "?" in opts, sorted(opts)
    assert isinstance(opts["?"], MenuOption)
    assert opts["?"].label == "Help"


@pytest.mark.unit
def test_the_town_option_keys_are_the_town_keys_plus_help_and_exit():
    opts = town_mod.town_menu_options(lambda *a, **k: None)
    assert sorted(o.letter for o in opts) == sorted(["C", "L", "P", "R", "T", "E", "I", "Y", "?", "X"])


@pytest.mark.unit
def test_question_mark_runs_the_town_help_and_nothing_else():
    shown = []
    ran = []
    help_fn = lambda **kw: shown.append(kw)
    opts = {o.letter: o for o in town_mod.town_menu_options(lambda *a, **k: ran.append(a), townhelp=help_fn)}
    opts["?"].action(MagicMock(debug=False), player="p")
    assert shown == [{"player": "p"}], "the town's help is shown, with the menu's arguments"
    assert ran == [], "no town option runs"


@pytest.mark.unit
def test_the_main_menu_passes_the_same_help_for_f1():
    src = inspect.getsource(town_mod.main)
    assert "help=townhelp" in src


@pytest.mark.unit
def test_the_bottom_bar_fragment_is_added_on_entry_and_removed_on_exit():
    src = inspect.getsource(town_mod.main)
    assert "add_help_fragment" in src and "remove_help_fragment" in src
    assert src.index("add_help_fragment") < src.index("while not done")
    assert src.index("remove_help_fragment") > src.index("while not done")


@pytest.mark.unit
def test_the_help_option_is_offered_even_with_no_town_target():
    """The town filter offers the help option without a town lookup. The option has no row in TOWN_MENU, so offering it
    must not depend on that table (a KeyError here stopped the town before its prompt)."""
    opts = town_mod.town_menu_options(lambda *a, **k: None, townhelp=lambda **kw: None)
    targets = {key: target for key, _title, target in town_mod.TOWN_MENU}
    assert "?" not in targets
    offered = [o.letter for o in opts if o.letter in ("X", "?") or o.letter in targets]
    assert "?" in offered and "X" in offered
