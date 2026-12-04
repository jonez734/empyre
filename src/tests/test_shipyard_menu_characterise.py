"""Characterisation of the shipyard menu's key handling, before it is converted to menu_next.

Pins what each key does today: Q leaves; B leaves the menu after one build attempt, whether or not capacity allows it;
an unknown key re-prompts. The shipyard visit question is answered 'no' or the menu is opened as needed. The
player is a stub, and the menu loop is driven through a fed reader.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

shipyard = importlib.import_module("empyre.shipyard")


def _player(ships=0, shipyards=1):
    p = MagicMock()
    p.ships = ships
    p.shipyards = shipyards
    p.getresource.return_value = {"singular": "coin", "plural": "coins", "price": 100}
    return p


def _run(keys, player=None, visit=True):
    """Drive shipyard.main. Returns (result, number of menu reads, echoes)."""
    player = player or _player()
    feed = list(keys)
    reads = []
    echoes = []

    def reader(prompt, *a, **k):
        reads.append(prompt)
        return feed.pop(0) if feed else "Q"

    # The fleet is read from empyre.__ship, so the fake database count is the ship count the test asks for.
    ship_count = player.ships
    with patch.object(shipyard.io, "inputboolean", return_value=visit), \
         patch.object(shipyard.io, "inputchar", side_effect=reader), \
         patch.object(shipyard.io, "inputchoice", side_effect=reader), \
         patch.object(shipyard.util, "heading", lambda *a, **k: None), \
         patch.object(shipyard.libship, "count", return_value=ship_count), \
         patch.object(shipyard.io, "echo", lambda *a, **k: echoes.append(str(a[0]) if a else "")):
        result = shipyard.main(argparse.Namespace(), player=player)
    return result, len(reads), echoes


def test_q_leaves_the_shipyard():
    result, reads, _ = _run(["Q"])
    assert result is True
    assert reads == 1, "Q leaves on its first read"


def test_b_builds_when_there_is_capacity_and_leaves_after_one_attempt():
    result, reads, echoes = _run(["B"], player=_player(ships=0, shipyards=1))
    assert result is True
    assert any("Build Ship" in e for e in echoes)
    assert reads == 1, "B leaves the menu after one build attempt"


def test_b_reads_the_capacity_constant_without_crashing():
    """Regression: shipyard read libship.SHIPSPERSHIPYARD, but empyre.ship does not define it (it lives in ship.lib),
    so pressing B raised AttributeError and never built anything."""
    result, reads, echoes = _run(["B"], player=_player(ships=0, shipyards=1))
    assert result is True


def test_b_without_capacity_says_so_and_leaves():
    # SHIPSPERSHIPYARD is 10, so one shipyard holds 10 ships; 10 + 1 exceeds it.
    result, reads, echoes = _run(["B"], player=_player(ships=10, shipyards=1))
    assert result is True
    assert any("enough shipyard capacity" in e for e in echoes)
    assert reads == 1


def test_an_unknown_key_re_prompts_and_does_not_exit():
    _, reads, echoes = _run(["Z", "Q"])
    assert reads == 2


def test_declining_the_visit_skips_the_menu():
    result, reads, echoes = _run([], visit=False)
    assert result is True
    assert reads == 0
    assert any("no shipyard visit" in e for e in echoes)
