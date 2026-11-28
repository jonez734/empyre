# Drive empyre's main menu loop on a real terminal with the database, session and player stubbed.
import argparse
from unittest.mock import MagicMock, patch
from contextlib import contextmanager

import importlib
empyre_main = importlib.import_module("empyre.main")
from bbsengine6 import io

player = MagicMock()
player.moniker = "tester"
player.rank = 1
player.isdirty.return_value = False
player.getresource.return_value = {"emoji": "", "singular": "coin", "plural": "coins"}

calls = []

def fake_runmodule(args, name, **kwargs):
    calls.append(name)
    io.echo(f"[ran {name}]")
    return True

@contextmanager
def fake_pool(args, dbname=None):
    yield MagicMock()

args = argparse.Namespace(debug=False, verbose=False, databasename="zoid6test",
                          databasehost="127.0.0.1", databaseport=5432)

import empyre.startup.main as startup_main
with patch.object(startup_main, "verify", return_value=True), \
     patch.object(empyre_main.database, "context_pool", fake_pool), \
     patch("empyre.auth.authenticate", return_value="tester"), \
     patch.object(empyre_main.libplayer, "select", return_value=player), \
     patch.object(empyre_main.lib, "runmodule", side_effect=fake_runmodule), \
     patch.object(empyre_main.libplayer, "show_status", side_effect=lambda a, p, **k: io.echo("[ran playerstatus]")), \
     patch.object(empyre_main.lib, "setbottombar"), \
     patch.object(empyre_main.lib, "_unregister_empyre_fragments"):
    empyre_main.main(args)
