# Drive empyre's maintenance menu on a real terminal. The sysop flag and every module call are stubbed.
import argparse
import importlib
from unittest.mock import MagicMock, patch

from bbsengine6 import io

maint = importlib.import_module("empyre.maint.main")

player = MagicMock()
player.moniker = "tester"
player.isdirty.return_value = False


def fake_runmodule(args, name, **kwargs):
    io.echo(f"[ran {name}]")
    return True


args = argparse.Namespace(debug=False, verbose=False, databasename="zoid6test",
                          databasehost="127.0.0.1", databaseport=5432)

with patch.object(maint.member, "checkflag", return_value=True), \
     patch.object(maint.libempyre, "runmodule", side_effect=fake_runmodule), \
     patch.object(maint.libempyre, "setbottombar"):
    maint.main(args, player=player)
