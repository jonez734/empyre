"""The ship edit loop's N (name) key prompts with a fixed label and the current name as the editable value.

Regression: it passed the current name as the prompt, so the old name showed as the label and the field started empty.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

lib = importlib.import_module("empyre.ship.lib")


def _ship(moniker="Argo"):
    s = MagicMock()
    s.moniker = moniker
    s.status = "docked"
    s.playermoniker = "tester"
    s.navigator = False
    s.kind = "cargo"
    s.location = "mainland"
    s.manifest = {}
    return s


def test_n_prompts_with_a_fixed_label_and_the_current_name_as_value():
    seen = {}

    def fake_inputshipname(args, prompt, currentmoniker="", **kw):
        seen["prompt"] = prompt
        seen["currentmoniker"] = currentmoniker
        return currentmoniker

    keys = iter(["N", "Q"])
    connect_ctx = MagicMock()
    connect_ctx.__enter__.return_value = object()
    with patch.object(lib.database, "connect", return_value=connect_ctx), \
         patch.object(lib, "inputshipname", side_effect=fake_inputshipname), \
         patch.object(lib.io, "inputchoice", side_effect=lambda *a, **k: next(keys)), \
         patch.object(lib.io, "echo", lambda *a, **k: None):
        lib._edit(argparse.Namespace(debug=False), "edit", _ship("Argo"), player=MagicMock(), pool=None)

    assert seen["prompt"] == "ship's moniker:", "the label must be fixed text, not the ship's name"
    assert seen["currentmoniker"] == "Argo", "the current name is the editable value"
