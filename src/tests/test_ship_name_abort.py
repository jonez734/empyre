"""An empty or whitespace-only Enter aborts ship naming, for both rename and commissioning, and saves nothing."""

import argparse
import importlib
from unittest.mock import MagicMock, patch

import pytest

main_mod = importlib.import_module("empyre.ship.main")
lib = importlib.import_module("empyre.ship.lib")


def _ship(moniker="Argo", status="docked"):
    s = MagicMock()
    s.moniker = moniker
    s.status = status
    s.playermoniker = "alice"
    s.navigator = False
    s.kind = "cargo"
    s.location = "mainland"
    s.manifest = {}
    return s


@pytest.mark.parametrize("entered", ["", "   ", "\t"])
def test_rename_with_a_blank_enter_aborts_and_saves_nothing(entered):
    ship = _ship("Argo")
    with patch.object(main_mod.libship, "inputshipname", return_value=entered), \
         patch.object(main_mod.io, "echo") as echo:
        changed = main_mod.rename(argparse.Namespace(debug=False), ship)
    assert changed is False
    ship.save.assert_not_called()
    assert any("aborted" in str(c.args[0]) for c in echo.call_args_list)


def test_rename_with_a_real_name_saves_it():
    ship = _ship("Argo")
    with patch.object(main_mod.libship, "inputshipname", return_value="Vega"), \
         patch.object(main_mod.io, "echo"):
        changed = main_mod.rename(argparse.Namespace(debug=False), ship)
    assert changed is True
    ship.save.assert_called_once_with(moniker="Vega")


@pytest.mark.parametrize("entered", ["", "   "])
def test_commissioning_name_with_a_blank_enter_leaves_the_ship_unnamed(entered):
    """The N key during build: a blank name must not replace the ship's name or change its status."""
    ship = _ship("", status="build")
    keys = iter(["N", "Q"])
    with patch.object(lib, "inputshipname", return_value=entered), \
         patch.object(lib.io, "inputchoice", side_effect=lambda *a, **k: next(keys)), \
         patch.object(lib.io, "echo"), \
         patch.object(lib.database, "connect") as connect:
        connect.return_value.__enter__.return_value = MagicMock()
        lib._edit(argparse.Namespace(debug=False), "build", ship,
                  player=MagicMock(moniker="alice"), pool=MagicMock())
    assert ship.moniker == ""
    assert ship.status == "build"


def test_commissioning_name_with_a_real_name_sets_it_and_docks_the_ship():
    ship = _ship("", status="build")
    keys = iter(["N", "Q"])
    with patch.object(lib, "inputshipname", return_value="Vega"), \
         patch.object(lib.io, "inputchoice", side_effect=lambda *a, **k: next(keys)), \
         patch.object(lib.io, "echo"), \
         patch.object(lib.database, "connect") as connect:
        connect.return_value.__enter__.return_value = MagicMock()
        lib._edit(argparse.Namespace(debug=False), "build", ship,
                  player=MagicMock(moniker="alice"), pool=MagicMock())
    assert ship.moniker == "Vega"
    assert ship.status == "docked"
