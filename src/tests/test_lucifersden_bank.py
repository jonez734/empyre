"""Lucifer's Den: a refused bank call must not change the player's serfs.

A loss refunds the bet and costs 10 serfs; a win pays out and costs 50 serfs. If the bank refuses the coin movement,
the serfs must stay as they were, and the round must not be recorded as won or lost.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

import pytest

lucifer = importlib.import_module("empyre.town.lucifersden")


def _run(bank, dice, serfs=2000, bet=100, pick=3):
    player = MagicMock(moniker="tester", coins=1000, serfs=serfs, land=100)
    player.getresource.return_value = {"singular": "coin", "plural": "coins", "emoji": ""}
    bets = iter([bet, None])
    picks = iter([pick])
    with patch.object(lucifer.bank, "BankService", return_value=bank), \
         patch.object(lucifer.random, "randint", return_value=3), \
         patch.object(lucifer.util, "diceroll", return_value=dice), \
         patch.object(lucifer.io, "inputinteger", side_effect=lambda *a, **k: (
             next(bets) if "Bet" in a[0] else next(picks))), \
         patch.object(lucifer.io, "inputboolean", return_value=True), \
         patch.object(lucifer.io, "echo"), \
         patch.object(lucifer.util, "heading"):
        lucifer.main(argparse.Namespace(debug=False), player=player, pool=MagicMock())
    return player


def test_a_refused_refund_on_a_loss_takes_no_serfs():
    bank = MagicMock()
    bank.add_funds.return_value = {"success": False, "message": "no"}
    bank.get_balance.return_value = 1000
    player = _run(bank, dice=6, pick=3)
    assert player.serfs == 2000


def test_an_accepted_refund_on_a_loss_takes_the_serfs():
    bank = MagicMock()
    bank.add_funds.return_value = {"success": True}
    bank.get_balance.return_value = 1000
    player = _run(bank, dice=6, pick=3)
    assert player.serfs == 1990


def test_a_refused_payout_on_a_win_takes_no_serfs():
    bank = MagicMock()
    bank.add_funds.return_value = {"success": False, "message": "no"}
    bank.get_balance.return_value = 1000
    player = _run(bank, dice=3, pick=3)
    assert player.serfs == 2000
