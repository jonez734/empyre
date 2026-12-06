"""The joust follows the archive's tournament (empire6 plus_emp6_tourney.lbl).

- Win (attacker has more than twice the target's nobles, line 9): a target noble swears loyalty (nobles +1, target -1),
  then the random tournament outcome still applies (line 19, goto random_outcome).
- Loss (line 21-22): the attacker loses a noble and the target gains one ("joins your opponent's army").
"""

from unittest.mock import MagicMock, patch

import pytest

from empyre.combat import joust
from empyre.combat.joust import main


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
    p.isdirty = False
    return p


@pytest.fixture
def otherplayer():
    op = MagicMock()
    op.moniker = "victim"
    op.membermoniker = "m2"
    op.land = 500
    op.nobles = 2
    return op


def test_a_win_still_rolls_the_tournament_outcome(test_args, player, otherplayer):
    rolled = []
    with patch("empyre.combat.joust.io.echo"), patch("empyre.combat.joust.libempyre.setbottombar"), \
         patch("empyre.combat.joust.libempyre.newsentry"), \
         patch.object(joust, "tournament_outcome", side_effect=lambda *a, **k: rolled.append(1)):
        main(test_args, player=player, otherplayer=otherplayer)
    assert rolled == [1]


def test_a_loss_moves_one_noble_from_the_attacker_to_the_target(test_args, player, otherplayer):
    player.nobles = 2
    otherplayer.nobles = 2  # equal nobles: not more than double, so the joust is lost
    with patch("empyre.combat.joust.io.echo"), patch("empyre.combat.joust.libempyre.setbottombar"), \
         patch("empyre.combat.joust.libempyre.newsentry"), \
         patch.object(joust, "tournament_outcome", side_effect=lambda *a, **k: None):
        main(test_args, player=player, otherplayer=otherplayer)
    assert player.nobles == 1
    assert otherplayer.nobles == 3


def test_a_loss_saves_both_players(test_args, player, otherplayer):
    player.nobles = 2
    otherplayer.nobles = 2
    with patch("empyre.combat.joust.io.echo"), patch("empyre.combat.joust.libempyre.setbottombar"), \
         patch("empyre.combat.joust.libempyre.newsentry"), \
         patch.object(joust, "tournament_outcome", side_effect=lambda *a, **k: None):
        main(test_args, player=player, otherplayer=otherplayer)
    player.save.assert_called()
    otherplayer.save.assert_called()
