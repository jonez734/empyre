"""The island attack checks the player has turns left today before it starts (player.TURNSPERDAY, play.py:60).

The turn is spent once per play by play.py; an attack does not spend another. So the check is: an island attack needs a
turn remaining, and at the cap it is refused without touching the island or the players.
"""

import importlib
from types import SimpleNamespace
from unittest.mock import patch

from empyre import player as libplayer

attackisland = importlib.import_module("empyre.combat.attackisland")
island_commit = importlib.import_module("empyre.combat.island_commit")


def test_a_player_with_turns_left_can_attack():
    p = SimpleNamespace(moniker="zz_a", turncount=5)
    assert attackisland.has_turn_left(p) is True


def test_a_player_at_the_daily_cap_cannot_attack():
    p = SimpleNamespace(moniker="zz_a", turncount=libplayer.TURNSPERDAY)
    assert attackisland.has_turn_left(p) is False


def test_a_player_over_the_cap_cannot_attack():
    p = SimpleNamespace(moniker="zz_a", turncount=libplayer.TURNSPERDAY + 3)
    assert attackisland.has_turn_left(p) is False


def test_the_last_turn_can_attack():
    p = SimpleNamespace(moniker="zz_a", turncount=libplayer.TURNSPERDAY - 1)
    assert attackisland.has_turn_left(p) is True


def test_at_the_cap_the_attack_is_refused_and_nothing_is_written():
    p = SimpleNamespace(moniker="zz_a", turncount=libplayer.TURNSPERDAY)
    with patch.object(island_commit, "attack_island") as attack, patch.object(
        attackisland.io, "inputstring", return_value="island-b"
    ), patch.object(attackisland.io, "echo") as echo:
        ok = attackisland.main(None, player=p, pool=None)
    attack.assert_not_called()
    assert ok is False
    assert any("turn" in str(c.args[0]).lower() for c in echo.call_args_list)


def test_with_turns_left_the_attack_runs():
    p = SimpleNamespace(moniker="zz_a", turncount=3)
    with patch.object(island_commit, "attack_island", return_value={"result": "defender", "turn_spent": True}) as attack, \
         patch.object(attackisland.io, "inputstring", return_value="island-b"), \
         patch.object(attackisland.io, "echo"):
        ok = attackisland.main(None, player=p, pool=None)
    attack.assert_called_once()
    assert ok is True
