"""The Iron Works is a menu_next menu: the options it offers, their keys, and who sees each one.

Buy cannons, buy cannonballs, sell cannons or cannonballs to the shop, and exit are offered to everyone. Restock is
offered only to a sysop. X is the exit, as in every empyre menu.
"""

import importlib

ironworks_menu = importlib.import_module("empyre.town.ironworks_menu")


def keys(opts):
    return {o.letter for o in opts}


def test_the_menu_offers_buy_and_sell_and_exit_to_everyone():
    opts = ironworks_menu.ironworks_options(lambda *a, **k: None, sysop=False)
    assert keys(opts) == {"C", "B", "S", "X"}


def test_a_sysop_also_sees_restock_and_the_info_screen():
    opts = ironworks_menu.ironworks_options(lambda *a, **k: None, sysop=True)
    assert keys(opts) == {"C", "B", "S", "R", "V", "X"}


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in ironworks_menu.ironworks_options(lambda *a, **k: None, sysop=False)}
    assert "Q" in opts["X"].aliases
    assert opts["X"].label == "Leave the Iron Works"


def test_every_option_has_a_label_for_the_help_screen():
    for o in ironworks_menu.ironworks_options(lambda *a, **k: None, sysop=True):
        assert o.label, f"option {o.letter} needs a label"


def test_the_menu_table_matches_the_offered_options():
    table = {key for key, _label, _sysop in ironworks_menu.IRONWORKS_MENU}
    offered = keys(ironworks_menu.ironworks_options(lambda *a, **k: None, sysop=True)) - {"X", "V"}
    assert table == offered
