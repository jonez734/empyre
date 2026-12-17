"""The Iron Works "O" key is a layer over the generic shop office: it runs bbsengine6's shop.office through runmodule for
the ironworks shop, and a refusal shows the reason (not only a generic line).
"""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

sm = importlib.import_module("empyre.town.ironworks.main")
empyre_lib = importlib.import_module("empyre.lib")
wrapper = importlib.import_module("empyre.town.lib")


def _player():
    return SimpleNamespace(moniker="zz_p")


@pytest.mark.unit
def test_o_runs_the_office_through_runmodule_for_the_ironworks_shop():
    seen = {}

    def fake_runmodule(args, name, **kwargs):
        seen["name"] = name
        seen["shop"] = kwargs.get("shop")
        seen["player"] = kwargs.get("player")
        return True

    answers = iter(["O", "X"])
    with patch.object(sm.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(empyre_lib, "runmodule", side_effect=fake_runmodule):
        sm._shop_loop(MagicMock(), _player(), "BSLOX", None)
    assert seen["name"] == "shop.office"
    assert seen["shop"] == "ironworks"
    assert seen["player"].moniker == "zz_p"


@pytest.mark.unit
def test_a_refused_office_shows_the_reason_not_only_the_generic_line():
    shown = []
    answers = iter(["O", "X"])
    with patch.object(sm.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(sm.io, "echo", side_effect=lambda text, **k: shown.append(str(text))), \
         patch.object(empyre_lib, "runmodule", return_value=False), \
         patch.object(empyre_lib, "refusal_reason", return_value="bad-signature"):
        sm._shop_loop(MagicMock(), _player(), "BSLOX", None)
    text = " ".join(shown)
    assert "out of date" in text or "bad-signature" in text, shown


@pytest.mark.unit
def test_the_office_goes_through_the_generic_runmodule_with_its_package():
    """The town wrapper prefixes 'town.' and drops the package, so the office must call empyre.lib.runmodule directly
    with packagename='bbsengine6'. Through the wrapper the name became empyre.town.shop.office, which does not exist."""
    seen = {}

    def spy(args, name, **kwargs):
        seen["name"] = name
        seen["packagename"] = kwargs.get("packagename")
        return True

    answers = iter(["O", "X"])
    with patch.object(sm.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(empyre_lib, "runmodule", side_effect=spy):
        sm._shop_loop(MagicMock(), _player(), "BSLOX", None)
    assert seen == {"name": "shop.office", "packagename": "bbsengine6"}


@pytest.mark.unit
def test_the_layer_does_not_resolve_to_the_town_wrapper():
    """The TUI resolves runmodule through top-level empyre.lib, not the town wrapper."""
    assert sm.run_office.__code__.co_consts is not None
    import inspect
    src = inspect.getsource(sm.run_office)
    assert "libempyre.runmodule" in src
    assert "from .. import lib" not in src


@pytest.mark.unit
def test_office_supplies_the_building_owner_sync_callback():
    conn = MagicMock()
    captured = {}

    def runmodule(args, name, **kwargs):
        captured.update(kwargs)
        return True

    with patch.object(empyre_lib, "runmodule", side_effect=runmodule), \
            patch.object(sm.service.building_service, "sync_shop_owner",
                         return_value={"success": True}) as sync:
        assert sm.run_office(MagicMock(), player=_player(), pool=None) is True
        assert captured["owner_sync"](conn, "ironworks", "zz_new_owner")["success"] is True
    sync.assert_called_once()
    assert sync.call_args.args[1:] == (conn, "ironworks", "zz_new_owner")
