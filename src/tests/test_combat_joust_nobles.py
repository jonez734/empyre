"""A joust won by nobles swaps a noble between the players. The swap must be saved, not dropped by an early return."""

from unittest.mock import MagicMock, patch

import pytest

from empyre.combat.joust import main
from .helpers import resource_stub


@pytest.fixture
def player():
    p = MagicMock()
    p.moniker = "challenger"
    p.membermoniker = "m1"
    p.land = 1000
    p.nobles = 5
    p.horses = 5
    p.serfs = 1000
    p.coins = 500
    p.grain = 5000
    p.shipyards = 1
    p.turncount = 0
    p.isdirty = False
    p.getresource.return_value = resource_stub("land", emoji="")
    return p


@pytest.fixture
def otherplayer():
    op = MagicMock()
    op.moniker = "victim"
    op.membermoniker = "m2"
    op.land = 500
    op.nobles = 2
    op.getresource.return_value = resource_stub("land", emoji="")
    return op


def test_nobles_win_saves_both_players(test_args, player, otherplayer):
    # 5 nobles against 2 is more than double, so the nobles win branch runs and returns early.
    # Pin the tournament roll to a non-noble outcome (1: acres), so only the swap is checked.
    with patch("empyre.combat.joust.util.diceroll", return_value=1), \
            patch("empyre.combat.joust.io.echo"), \
            patch("empyre.combat.joust.libempyre.setbottombar"), \
            patch("empyre.combat.joust.libempyre.newsentry"):
        result = main(test_args, player=player, otherplayer=otherplayer)
    assert result is True
    assert player.nobles == 6
    assert otherplayer.nobles == 1
    player.save.assert_called()
    otherplayer.save.assert_called()
