"""The credit-to-coin exchange must not add coins when the bank refuses the debit."""

import argparse
import importlib
from unittest.mock import MagicMock, patch

import pytest

mod = importlib.import_module("empyre.town.naturaldisasterbank")


@pytest.fixture
def args():
    return argparse.Namespace(debug=False, databasename="zoid6test")


def _run(args, bank, amount):
    player = MagicMock(moniker="tester", coins=0)
    player.getresource.return_value = {"singular": "coin", "plural": "coins", "emoji": ""}
    with patch.object(mod.bank, "BankService", return_value=bank), \
         patch.object(mod.io, "inputinteger", return_value=amount), \
         patch.object(mod.io, "echo"), \
         patch.object(mod.util, "heading"), \
         patch.object(mod, "setbottombar", create=True):
        mod.main(args, player=player, pool=MagicMock())
    return player


def test_a_refused_debit_adds_no_coins(args):
    bank = MagicMock()
    bank.get_balance.return_value = 10
    bank.remove_funds.return_value = {"success": False, "message": "no"}
    player = _run(args, bank, amount=5)
    bank.add_funds.assert_not_called()
    assert player.coins == 0


def test_a_successful_exchange_debits_then_credits(args):
    bank = MagicMock()
    bank.get_balance.return_value = 10
    bank.remove_funds.return_value = {"success": True}
    _run(args, bank, amount=5)
    bank.remove_funds.assert_called_once()
    bank.add_funds.assert_called_once()
