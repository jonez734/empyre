"""Ship-name tab completion follows bbsengine6's completer contract and completes only the player's own ships.

Regression: completeShipName was readline-style (complete(text, state)), which inputstring never calls, so ship names
never completed.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

lib = importlib.import_module("empyre.ship.lib")
completemoniker = importlib.import_module("bbsengine6.io.completemoniker").completemoniker


def test_completeShipName_is_gone():
    assert not hasattr(lib, "completeShipName")


def test_the_ship_completer_is_completemoniker_over_empyre_ship_for_this_player():
    c = lib.shipnamecompleter(argparse.Namespace(debug=False), conn=object(), player=MagicMock(moniker="alice"))
    assert isinstance(c, completemoniker)
    assert c.table == "empyre.ship"
    assert c.columns == ["moniker"]
    assert c.where == ("playermoniker", "alice")


def test_the_edit_name_prompt_uses_the_ship_name_completer():
    seen = {}

    def fake_inputshipname(args, prompt, currentmoniker="", **kw):
        seen.update(kw)
        return currentmoniker

    keys = iter(["N", "Q"])
    with patch.object(lib, "inputshipname", side_effect=fake_inputshipname), \
         patch.object(lib.io, "inputchoice", side_effect=lambda *a, **k: next(keys)), \
         patch.object(lib.io, "echo", lambda *a, **k: None), \
         patch.object(lib.database, "connect") as connect:
        connect.return_value.__enter__.return_value = object()
        ship = MagicMock(moniker="Argo", status="docked", playermoniker="alice", navigator=False, kind="cargo",
                         location="mainland", manifest={})
        lib._edit(argparse.Namespace(debug=False), "edit", ship, player=MagicMock(moniker="alice"), pool=object())

    assert isinstance(seen.get("completer"), completemoniker)
    assert seen["completer"].where == ("playermoniker", "alice")
