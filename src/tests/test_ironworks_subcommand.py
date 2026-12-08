"""`empyre ironworks` runs the Iron Works directly, as `town`, `dock` and `ship` do. It is a subcommand, not a
default module, so a plain play is unchanged."""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from empyre import lib as empyre_lib

ironworks = importlib.import_module("empyre.ironworks")


def test_ironworks_is_a_subcommand():
    assert "ironworks" in empyre_lib.SUBCOMMANDS


def test_ironworks_is_not_a_default_module():
    assert "ironworks" not in empyre_lib.DEFAULT_MODULES


def test_the_subcommand_parses_to_ironworks():
    parser = empyre_lib.buildargs()
    args = parser.parse_args(["ironworks"])
    assert args._subparser == "ironworks"


def test_the_module_has_the_standard_entry_points():
    for name in ("init", "access", "buildargs", "main"):
        assert callable(getattr(ironworks, name, None)), name


def test_main_refuses_when_there_is_no_player():
    with patch.object(ironworks.io, "echo"):
        assert ironworks.main(MagicMock(), player=None) is False


def test_main_sets_the_bottom_bar_and_runs_the_iron_works_menu():
    player = SimpleNamespace(moniker="zz_p")
    with patch.object(ironworks.libempyre, "setbottombar") as bar, \
         patch.object(ironworks.ironworks_screen, "main", return_value=True) as screen:
        assert ironworks.main(MagicMock(), player=player, pool=None) is True
    bar.assert_called_once()
    assert bar.call_args.args[1] == "ironworks"
    screen.assert_called_once()
