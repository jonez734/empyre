# Drive empyre's combat menu on a real terminal. The opponent is chosen by a stub; attacks are stubbed.
import argparse
import importlib
from unittest.mock import MagicMock, patch

from bbsengine6 import io

combat = importlib.import_module("empyre.combat.main")

player = MagicMock()
player.moniker = "attacker"
player.rank = 1
player.isdirty.return_value = False

otherplayer = MagicMock()
otherplayer.moniker = "victim"
otherplayer.isdirty.return_value = False


def fake_runmodule(args, name, **kwargs):
    io.echo(f"[ran {name}]")
    return True


args = argparse.Namespace(debug=False, verbose=False, databasename="zoid6test",
                          databasehost="127.0.0.1", databaseport=5432)

with patch.object(combat.libplayer, "select", return_value=otherplayer), \
     patch.object(combat.lib, "runmodule", side_effect=fake_runmodule), \
     patch.object(combat.libempyre, "setbottombar"):
    combat.main(args, player=player)
