"""Characterisation of the ship edit loop's keys, before it is converted to read_menu.

Pins what each key does today: Q quits; A buys a navigator when the player has the coins and refuses when not; K sets
the kind; an unknown key re-prompts. O (owner) has no branch and is recorded as such.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

lib = importlib.import_module("empyre.ship.lib")


def _ship(**kw):
    s = MagicMock()
    s.moniker = kw.get("moniker", "Argo")
    s.status = kw.get("status", "docked")
    s.playermoniker = kw.get("playermoniker", "alice")
    s.navigator = kw.get("navigator", False)
    s.kind = kw.get("kind", "cargo")
    s.location = "mainland"
    s.manifest = {}
    return s


def _player(coins=1000, price=500):
    p = MagicMock()
    p.moniker = "alice"
    p.coins = coins
    p.getresource.return_value = {"singular": "navigator", "plural": "navigators", "price": price}
    return p


def _run(keys, ship=None, player=None, kinds=()):
    """Drive _edit with the given keys. Returns (result ship, prompts seen, echoes)."""
    feed = list(keys)
    kind_feed = list(kinds)
    prompts = []
    echoes = []
    ctx = MagicMock()
    ctx.__enter__.return_value = object()

    def reader(prompt, *a, **k):
        # The kind prompt is the only inputchoice call with the "CPM" options; everything else is the edit loop.
        if a and a[0] == "CPM":
            return kind_feed.pop(0)
        prompts.append(prompt)
        return feed.pop(0) if feed else "Q"

    # The navigator is paid through the bank; a fake bank that accepts the debit keeps these tests off the database.
    fake_bank = MagicMock()
    balance = {"coins": player.coins if player else 0}

    def remove(moniker, amount, **kwargs):
        balance["coins"] -= amount
        return {"success": True}

    fake_bank.remove_funds.side_effect = remove
    fake_bank.get_balance.side_effect = lambda moniker: balance["coins"]
    with patch.object(lib.database, "connect", return_value=ctx), \
         patch.object(lib.bank, "BankService", return_value=fake_bank), \
         patch.object(lib.io, "inputchoice", side_effect=reader), \
         patch.object(lib.io, "echo", lambda *a, **k: echoes.append(str(a[0]) if a else "")):
        result = lib._edit(argparse.Namespace(debug=False), "edit", ship or _ship(),
                           player=player or _player(), pool=object())
    return result, prompts, echoes


def test_q_quits_on_the_first_read():
    _, prompts, echoes = _run(["Q"])
    assert len(prompts) == 1
    assert "Quit" in echoes


def test_an_unknown_key_re_prompts_and_does_not_quit():
    _, prompts, _ = _run(["Z", "Q"])
    assert len(prompts) == 2


def test_a_buys_a_navigator_when_the_player_has_the_coins():
    player = _player(coins=1000, price=500)
    ship = _ship()
    _run(["A", "Q"], ship=ship, player=player)
    assert ship.navigator is True
    assert player.coins == 500


def test_a_refuses_a_navigator_without_the_coins():
    player = _player(coins=100, price=500)
    ship = _ship()
    _, _, echoes = _run(["A", "Q"], ship=ship, player=player)
    assert ship.navigator is False
    assert player.coins == 100
    assert any("to purchase a navigator" in e for e in echoes)


def test_k_sets_the_kind_from_the_choice():
    ship = _ship(kind="cargo")
    _run(["K", "Q"], ship=ship, kinds=["P"])
    assert ship.kind == "passenger"


def test_k_military_sets_carrier():
    ship = _ship(kind="cargo")
    _run(["K", "Q"], ship=ship, kinds=["M"])
    assert ship.kind == "carrier"


def test_o_owner_has_no_branch_and_does_nothing():
    """Recorded, not fixed: O is shown in the edit screen but has no action (see ship-edit-read-menu todo)."""
    ship = _ship()
    before = dict(vars(ship))
    _, prompts, _ = _run(["O", "Q"], ship=ship)
    assert len(prompts) == 2
    assert ship.playermoniker == before["playermoniker"]
