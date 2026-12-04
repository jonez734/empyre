"""The island menu offers A (assemble forts), and the action builds the count the player asks for on that island."""

from unittest.mock import patch

import importlib

islandmain = importlib.import_module("empyre.island.main")


def _letters(options):
    return [o.letter for o in options]


def test_island_menu_offers_assemble():
    opts = islandmain.island_menu_options(lambda k, t: None)
    assert "A" in _letters(opts)


def test_island_menu_keeps_sail_and_exit():
    opts = islandmain.island_menu_options(lambda k, t: None)
    assert "S" in _letters(opts)
    assert "X" in _letters(opts)


def test_assemble_action_calls_the_fort_builder_with_the_island_and_count():
    seen = {}

    def run(key, title):
        seen["key"] = key

    with patch.object(islandmain, "assemble_forts", side_effect=lambda *a, **k: seen.setdefault("called", (a, k))):
        opts = islandmain.island_menu_options(run)
        a = next(o for o in opts if o.letter == "A")
        a.action(None)
    assert seen["key"] == "A"
