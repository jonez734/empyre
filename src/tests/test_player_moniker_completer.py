"""Player-name prompts tab-complete player monikers through bbsengine6's completer contract.

Regression: completePlayerName was readline-style (complete(text, state)), which inputstring never calls,
and it selected a `name` column that empyre.player does not have. Player prompts now use
bbsengine6.io.completemoniker over empyre.player.moniker.
"""

import argparse
import importlib
from unittest.mock import patch

from bbsengine6 import io as bbsio

player = importlib.import_module("empyre.player")
completemoniker_mod = importlib.import_module("bbsengine6.io.completemoniker")
completemoniker = completemoniker_mod.completemoniker


class _Ctx:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self.value

    def __exit__(self, *a):
        return False


def test_completePlayerName_is_gone():
    assert not hasattr(player, "completePlayerName")


def test_player_prompt_passes_a_bbsengine6_completer():
    seen = {}

    def fake_inputstring(prompt, oldvalue="", **kw):
        seen.update(kw)
        return ""

    with patch.object(player.io, "inputstring", fake_inputstring), patch.object(
        player.database, "connect", lambda *a, **k: _Ctx(object())
    ):
        player.inputplayername("player name: ", "", args=argparse.Namespace(), pool=object())

    completer = seen.get("completer")
    assert isinstance(completer, completemoniker)
    assert completer.table == "empyre.player"
    assert completer.columns == ["moniker"]


def test_completer_matches_player_monikers(monkeypatch):
    """The completer returns real monikers from empyre.player (not a missing `name` column)."""
    rows = [{"moniker": "Zeta"}, {"moniker": "zed"}]

    class _Cur:
        def __init__(self):
            self.last = None

        def execute(self, query, params=None):
            self.last = (query, params)

        def fetchall(self):
            return [(r["moniker"],) for r in rows]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class _Conn:
        def cursor(self, *a, **k):
            return _Cur()

    c = completemoniker(_Conn(), "empyre.player", ["moniker"])
    matches = c("z")
    assert matches == ["Zeta", "zed"]
