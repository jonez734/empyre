# Drive empyre's town menu on a real terminal with the player and module dispatch stubbed.
import argparse
import importlib
from unittest.mock import MagicMock, patch

from bbsengine6 import io

town = importlib.import_module("empyre.town.main")

player = MagicMock()
player.moniker = "tester"
player.rank = 1
player.isdirty.return_value = False


def fake_runmodule(args, name, **kwargs):
    io.echo(f"[ran {name}]")
    return True


args = argparse.Namespace(debug=False, verbose=False, databasename="zoid6test",
                          databasehost="127.0.0.1", databaseport=5432)

with patch.object(town.lib, "runmodule", side_effect=fake_runmodule), \
     patch.object(town.lib, "checkmodule", return_value=True), \
     patch.object(town.libempyre, "setbottombar"), \
     patch.object(town.libplayer, "show_status", side_effect=lambda a, p, **k: io.echo("[ran playerstatus]")):
    town.main(args, player=player)
