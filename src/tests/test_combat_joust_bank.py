"""Joust coin outcomes go through the bank, and player.coins is only a cache of the bank balance.

Win (dice 3) adds 1000 through BankService.add_funds; loss (dice 4) removes 1000 through remove_funds, and only
when the player can afford it. player.coins is then set from the bank's balance.
"""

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
    p.nobles = 5  # more than twice the target's 2 nobles: the archive's win branch, which rolls the tournament
    p.horses = 5
    p.serfs = 1000
    p.coins = 500
    p.grain = 5000
    p.shipyards = 1
    p.turncount = 0
    p.isdirty = False
    p.getresource.return_value = resource_stub("coins", emoji="")
    return p


@pytest.fixture
def otherplayer():
    op = MagicMock()
    op.moniker = "victim"
    op.membermoniker = "m2"
    op.land = 500
    op.nobles = 2  # joust needs at least 2 opposing nobles, or it returns early
    op.coins = 0
    op.getresource.return_value = resource_stub("land", emoji="")
    return op


def _run(args, player, otherplayer, dice, bank):
    with patch("empyre.combat.joust.io.echo"), \
            patch("empyre.combat.joust.libempyre.setbottombar"), \
            patch("empyre.combat.joust.libempyre.newsentry"), \
            patch("empyre.combat.joust.util.diceroll", return_value=dice), \
            patch("empyre.combat.joust.bank.BankService", return_value=bank), \
            patch.object(player, "adjust"), patch.object(player, "save"), \
            patch.object(otherplayer, "adjust"), patch.object(otherplayer, "save"):
        return main(args, player=player, otherplayer=otherplayer)


def test_win_adds_1000_through_the_bank(test_args, player, otherplayer):
    bank = MagicMock()
    bank.get_balance.return_value = 1500
    _run(test_args, player, otherplayer, dice=3, bank=bank)
    bank.add_funds.assert_called_once()
    assert bank.add_funds.call_args.args[:2] == ("challenger", 1000)
    assert player.coins == 1500


def test_loss_removes_1000_through_the_bank_when_affordable(test_args, player, otherplayer):
    bank = MagicMock()
    bank.get_balance.return_value = 4000
    player.coins = 5000
    _run(test_args, player, otherplayer, dice=4, bank=bank)
    bank.remove_funds.assert_called_once()
    assert bank.remove_funds.call_args.args[:2] == ("challenger", 1000)
    assert player.coins == 4000


def test_loss_is_skipped_when_the_player_cannot_afford_it(test_args, player, otherplayer):
    bank = MagicMock()
    bank.get_balance.return_value = 500
    player.coins = 500
    _run(test_args, player, otherplayer, dice=4, bank=bank)
    bank.remove_funds.assert_not_called()
    assert player.coins == 500
