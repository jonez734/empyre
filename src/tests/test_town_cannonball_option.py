"""The town offers cannonballs (key B), and the menu shows it."""

import importlib

town = importlib.import_module("empyre.town.main")


def test_the_town_menu_offers_cannonballs_on_key_b():
    keys = {key: target for key, _title, target in town.TOWN_MENU}
    assert keys.get("B") == "cannonballs"


def test_the_town_menu_option_is_built_with_the_cannonball_module():
    opts = {o.letter: o for o in town.town_menu_options(lambda *a, **k: None)}
    assert "B" in opts
    assert opts["B"].module_path == "cannonballs"
