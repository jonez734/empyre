# Drive empyre's Iron Works shop loop on a real terminal, with the shop data and the office stubbed.
import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from bbsengine6 import io

sm = importlib.import_module("empyre.town.ironworks.string_menu")

player = SimpleNamespace(moniker="tester")

with patch.object(sm, "add_help_fragment"), patch.object(sm, "remove_help_fragment"), \
     patch.object(sm, "run_office", side_effect=lambda *a, **k: io.echo("[ran office]") or True):
    sm.run_loop(MagicMock(), player, sysop=True, owner=False, pool=None)
io.echo("RESULT: left the shop")
