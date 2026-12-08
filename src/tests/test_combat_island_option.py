"""The island attack option in the combat menu is off unless combat.island_attack_enabled is true.

Island attacks are not playable until forts and cannonballs are decided (handbook/todo/forts-and-cannonballs.md), so
the option is hidden by default. The gate reads empyre.json.
"""

import importlib
import json

combat_mod = importlib.import_module("empyre.combat.main")


def _cfg(tmp_path, enabled):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"combat": {"island_attack_enabled": enabled}}), encoding="utf-8")
    return str(p)


def test_the_island_option_is_hidden_when_the_flag_is_absent(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"combat": {}}), encoding="utf-8")
    assert combat_mod.island_attack_enabled(str(p)) is False


def test_the_island_option_is_hidden_when_the_config_is_missing(tmp_path):
    assert combat_mod.island_attack_enabled(str(tmp_path / "nope.json")) is False


def test_the_island_option_is_shown_only_when_enabled(tmp_path):
    assert combat_mod.island_attack_enabled(_cfg(tmp_path, True)) is True
    assert combat_mod.island_attack_enabled(_cfg(tmp_path, False)) is False


def test_the_menu_has_no_island_key_by_default():
    opts = {o.letter for o in combat_mod.combat_menu_options(lambda *a, **k: None)}
    assert "7" not in opts and "I" not in opts


def test_the_menu_adds_the_island_key_when_enabled():
    opts = {
        o.letter: o
        for o in combat_mod.combat_menu_options(lambda *a, **k: None, island_attack=True)
    }
    assert "I" in opts
    assert opts["I"].module_path == "attackisland"
    assert "Island" in opts["I"].label


def test_the_island_key_does_not_change_the_exit():
    opts = {
        o.letter: o
        for o in combat_mod.combat_menu_options(lambda *a, **k: None, island_attack=True)
    }
    assert "Q" in opts["X"].aliases and "6" in opts["X"].aliases
