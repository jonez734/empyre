"""Characterisation of ship load and unload, before any change.

The resource selection and the amount prompt are stubbed; the save calls are stubbed so no database is needed. These
pin the messages and the resulting player and manifest values, so later changes can be checked against them.
"""

import argparse
import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

load_mod = importlib.import_module("empyre.ship.load")
unload_mod = importlib.import_module("empyre.ship.unload")


def _player(**res):
    p = MagicMock()
    p.resources = {}
    p.save = MagicMock()
    p.adjust = MagicMock()
    for name, value in res.items():
        setattr(p, name, value)
    p.getresource.return_value = {"singular": "bushel", "plural": "bushels", "emoji": ""}
    return p


def _ship(manifest=None):
    s = MagicMock()
    s.manifest = dict(manifest or {})
    s.adjust = MagicMock()
    s.save = MagicMock()
    return s


def _op(status, pk=None):
    return SimpleNamespace(status=status, item=SimpleNamespace(pk=pk) if pk else None)


def _echoes():
    out = []
    return out, (lambda *a, **k: out.append(str(a[0]) if a else ""))


# ---- load ---------------------------------------------------------------

def _load(player, ship, op, amount):
    out, echo = _echoes()
    with patch.object(load_mod.libempyre, "selectresource", return_value=op), \
         patch.object(load_mod.io, "inputinteger", return_value=amount), \
         patch.object(load_mod.io, "echo", echo):
        result = load_mod.main(argparse.Namespace(debug=False), player=player, ship=ship)
    return result, out


def test_load_moves_an_amount_from_the_player_onto_the_manifest():
    player = _player(grain=10)
    ship = _ship({})
    result, _ = _load(player, ship, _op("ok", "grain"), 4)
    assert result is True
    assert player.grain == 6
    assert ship.manifest["grain"] == {"value": 4}


def test_load_adds_to_an_existing_manifest_entry():
    player = _player(grain=10)
    ship = _ship({"grain": {"value": 3}})
    _load(player, ship, _op("ok", "grain"), 2)
    assert player.grain == 8
    assert ship.manifest["grain"]["value"] == 5


def test_load_over_the_stock_is_refused_and_moves_nothing():
    player = _player(grain=2)
    ship = _ship({})
    result, out = _load(player, ship, _op("ok", "grain"), 5)
    assert result is True
    assert player.grain == 2
    assert "grain" not in ship.manifest
    assert any("You are short by" in e for e in out)


def test_load_zero_or_negative_is_refused():
    player = _player(grain=2)
    ship = _ship({})
    result, out = _load(player, ship, _op("ok", "grain"), -1)
    assert player.grain == 2
    assert any("greater than zero" in e for e in out)


def test_load_aborted_amount_says_aborted_and_moves_nothing():
    player = _player(grain=2)
    ship = _ship({})
    _, out = _load(player, ship, _op("ok", "grain"), None)
    assert player.grain == 2
    assert "aborted." in out


def test_load_cancelled_selection_returns_without_prompting():
    player = _player(grain=2)
    ship = _ship({})
    out, echo = _echoes()
    with patch.object(load_mod.libempyre, "selectresource", return_value=_op("cancelled")), \
         patch.object(load_mod.io, "inputinteger") as amount, \
         patch.object(load_mod.io, "echo", echo):
        assert load_mod.main(argparse.Namespace(debug=False), player=player, ship=ship) is True
    amount.assert_not_called()


def test_load_saves_both_models_and_commits_on_the_runmodule_connection():
    args = argparse.Namespace(debug=False)
    conn = MagicMock()
    player = _player(grain=10)
    ship = _ship({})
    with patch.object(load_mod.libempyre, "selectresource", return_value=_op("ok", "grain")), \
            patch.object(load_mod.io, "inputinteger", return_value=4), \
            patch.object(load_mod.io, "echo"), \
            patch.object(load_mod.shiplib.database, "commit", return_value=True) as commit:
        assert load_mod.main(args, player=player, ship=ship, conn=conn) is True

    player.save.assert_called_once_with(commit=False, conn=conn)
    ship.save.assert_called_once_with(commit=False, conn=conn)
    commit.assert_called_once_with(args, conn=conn)


# ---- unload -------------------------------------------------------------

def _unload(player, ship, op, amount):
    out, echo = _echoes()
    with patch.object(unload_mod.manifest, "select_item", return_value=op), \
         patch.object(unload_mod.io, "inputinteger", return_value=amount), \
         patch.object(unload_mod.io, "echo", echo):
        result = unload_mod.main(argparse.Namespace(debug=False), player=player, ship=ship)
    return result, out


def test_unload_moves_an_amount_from_the_manifest_to_the_player():
    player = _player(grain=1)
    ship = _ship({"grain": {"value": 5}})
    result, _ = _unload(player, ship, _op("ok", "grain"), 2)
    assert result is True
    assert player.grain == 3
    assert ship.manifest["grain"]["value"] == 3


def test_unload_over_the_manifest_is_refused():
    player = _player(grain=1)
    ship = _ship({"grain": {"value": 2}})
    _, out = _unload(player, ship, _op("ok", "grain"), 9)
    assert player.grain == 1
    assert ship.manifest["grain"]["value"] == 2
    assert any("This ship has" in e for e in out)


def test_unload_zero_aborts_and_moves_nothing():
    player = _player(grain=1)
    ship = _ship({"grain": {"value": 2}})
    _, out = _unload(player, ship, _op("ok", "grain"), 0)
    assert player.grain == 1
    assert "aborted." in out


def test_unload_a_resource_not_on_board_says_so():
    player = _player(grain=1)
    ship = _ship({})
    _, out = _unload(player, ship, _op("ok", "grain"), 1)
    assert any("do not have any grain on board" in e for e in out)


def test_unload_saves_both_models_and_commits_on_the_runmodule_connection():
    args = argparse.Namespace(debug=False)
    conn = MagicMock()
    player = _player(grain=1)
    ship = _ship({"grain": {"value": 5}})
    with patch.object(unload_mod.manifest, "select_item", return_value=_op("ok", "grain")), \
            patch.object(unload_mod.io, "inputinteger", return_value=2), \
            patch.object(unload_mod.io, "echo"), \
            patch.object(unload_mod.shiplib.database, "commit", return_value=True) as commit:
        assert unload_mod.main(args, player=player, ship=ship, conn=conn) is True

    player.save.assert_called_once_with(commit=False, conn=conn)
    ship.save.assert_called_once_with(commit=False, conn=conn)
    commit.assert_called_once_with(args, conn=conn)
