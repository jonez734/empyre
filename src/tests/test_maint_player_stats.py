"""Maintenance: a sysop's Your Stats (Y) prompts for a player name through player.inputplayername.

Regression: the call went to empyre.lib.inputplayername, which does not exist, so it raised AttributeError. The
function lives in empyre.player. The test pins the call target by reading the source, and checks the function
exists where maintenance now looks for it.
"""

import importlib
import inspect

from empyre import lib as libempyre
from empyre import player as libplayer

maint_mod = importlib.import_module("empyre.maint.main")


def test_the_inputplayername_function_lives_in_player_not_lib():
    assert callable(getattr(libplayer, "inputplayername", None))
    assert not hasattr(libempyre, "inputplayername")


def test_maintenance_calls_inputplayername_through_the_player_module():
    src = inspect.getsource(maint_mod.main)
    assert "libplayer.inputplayername(" in src
    assert "libempyre.inputplayername(" not in src
