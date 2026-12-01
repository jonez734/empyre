"""Buying a navigator must debit the bank, not only the player's local coins.

A local-only debit is undone by sync_player_coins on the next load, which reads the bank balance. The navigator would
then be free. The purchase must go through the bank, as trade() does.
"""

import argparse
from unittest.mock import MagicMock, patch

import pytest

from empyre.ship import lib as libship


@pytest.fixture
def args():
    return argparse.Namespace(debug=False, trade_fee=0, databasename="zoid6test")


def test_a_navigator_purchase_debits_the_bank(args):
    player = MagicMock(moniker="tester", coins=1000)
    player.getresource.return_value = {"price": 500, "singular": "navigator", "plural": "navigators"}
    ship = MagicMock(moniker="Argo", status="docked", playermoniker="tester", navigator=False, kind="cargo",
                     location="mainland", manifest={})
    bank = MagicMock()
    bank.remove_funds.return_value = {"success": True}
    bank.get_balance.return_value = 500
    keys = iter(["A", "Q"])
    with patch.object(libship, "io") as io, \
         patch.object(libship.bank, "BankService", return_value=bank), \
         patch.object(libship.io, "inputchoice", side_effect=lambda *a, **k: next(keys)), \
         patch.object(libship.database, "connect") as connect:
        connect.return_value.__enter__.return_value = MagicMock()
        libship._edit(args, "edit", ship, player=player, pool=MagicMock())
    bank.remove_funds.assert_called_once()
    assert player.coins == 500
    assert ship.navigator is True


def test_a_navigator_purchase_the_bank_refuses_changes_nothing(args):
    player = MagicMock(moniker="tester", coins=1000)
    player.getresource.return_value = {"price": 500, "singular": "navigator", "plural": "navigators"}
    ship = MagicMock(moniker="Argo", status="docked", playermoniker="tester", navigator=False, kind="cargo",
                     location="mainland", manifest={})
    bank = MagicMock()
    bank.remove_funds.return_value = {"success": False, "message": "no"}
    keys = iter(["A", "Q"])
    with patch.object(libship, "io"), \
         patch.object(libship.bank, "BankService", return_value=bank), \
         patch.object(libship.io, "inputchoice", side_effect=lambda *a, **k: next(keys)), \
         patch.object(libship.database, "connect") as connect:
        connect.return_value.__enter__.return_value = MagicMock()
        libship._edit(args, "edit", ship, player=player, pool=MagicMock())
    assert player.coins == 1000
    assert ship.navigator is False
