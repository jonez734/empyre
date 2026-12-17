"""Characterisation of the ship menu's key handling, before its inline bodies are lifted into functions.

These pin what each key does today, so the lift and the later conversion to menu_next cannot change it silently.
The database and the ship/player objects are stubbed; the menu loop itself is driven with a fed reader.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

ship_main = importlib.import_module("empyre.ship.main")


def _ship(moniker="Argo"):
    s = MagicMock()
    s.moniker = moniker
    return s


def _player():
    p = MagicMock()
    p.ships = 1
    p.shipyards = 1
    p.moniker = "tester"
    return p


class _Ctx:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self.value

    def __exit__(self, *a):
        return False


def _run(keys, ship=None, player=None, inputs=()):
    """Drive ship_main.main with the given keys (one per prompt) and the given inputshipname answers."""
    ship = ship or _ship()
    player = player or _player()
    feed = list(keys)
    names = list(inputs)
    seen = {"runmodule": [], "module_kwargs": [], "save": []}

    def reader(*a, **k):
        return feed.pop(0) if feed else "X"

    def fake_runmodule(args, name, **kw):
        seen["runmodule"].append(name)
        seen["module_kwargs"].append(kw)
        return True

    def fake_inputshipname(args, prompt, current="", **kw):
        return names.pop(0)

    # The loop saves the ship on every pass with no moniker; only a rename passes moniker=, so record just those.
    ship.save.side_effect = lambda *a, **k: seen["save"].append(k["moniker"]) if k.get("moniker") else None

    conn = MagicMock()
    seen["conn"] = conn
    # Live callers do not pass conn into the ship module; main opens its own connection, stubbed here.
    with patch.object(ship_main.database, "connect", lambda *a, **k: _Ctx(conn)), \
         patch.object(ship_main.libship, "selectship", return_value=ship), \
         patch.object(ship_main.libship, "runmodule", side_effect=fake_runmodule), \
         patch.object(ship_main.libship, "inputshipname", side_effect=fake_inputshipname), \
         patch.object(ship_main.libempyre, "setbottombar"), \
         patch.object(ship_main.libship, "SHIPSPERSHIPYARD", 5), \
          patch.object(ship_main.io, "getch", side_effect=reader), \
         patch.object(ship_main.io, "echo", lambda *a, **k: None):
        result = ship_main.main(argparse.Namespace(debug=False), player=player)
    return result, seen


def test_x_exits_the_ship_menu():
    result, seen = _run(["X"])
    assert result is True
    assert seen["runmodule"] == []


def test_q_also_exits():
    result, seen = _run(["Q"])
    assert result is True
    assert seen["runmodule"] == []


def test_l_runs_the_load_module_with_the_ship():
    _, seen = _run(["L", "X"])
    assert seen["runmodule"] == ["load"]
    assert seen["module_kwargs"][0]["conn"] is seen["conn"]
    assert seen["module_kwargs"][0]["ship"] is not None


def test_u_runs_the_unload_module_with_the_ship():
    _, seen = _run(["U", "X"])
    assert seen["runmodule"] == ["unload"]
    assert seen["module_kwargs"][0]["conn"] is seen["conn"]
    assert seen["module_kwargs"][0]["ship"] is not None


def test_s_runs_the_sail_module_with_the_ship():
    _, seen = _run(["S", "X"])
    assert seen["runmodule"] == ["sail"]


def test_m_with_the_same_name_says_no_change_and_does_not_save():
    _, seen = _run(["M", "X"], inputs=["Argo"])
    assert seen["save"] == []


def test_m_with_a_new_name_saves_it():
    _, seen = _run(["M", "X"], inputs=["Vega"])
    assert seen["save"] == ["Vega"]


def test_an_unknown_key_does_not_exit_and_does_not_dispatch():
    _, seen = _run(["Z", "X"])
    assert seen["runmodule"] == []
    assert seen["save"] == []
