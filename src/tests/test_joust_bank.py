"""A joust's coin outcome is reported, and the coins changed, only when the bank accepts the change.

The roll is forced to the coin outcomes (3 wins 1000 coins, 4 loses 1000 coins) and the bank is made to refuse.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

import pytest

joust = importlib.import_module("empyre.combat.joust")


def _run(roll, bank):
    # Gates before the roll: horses, serfs, the opponent's nobles, and no noble win. Set so the roll is reached.
    player = MagicMock(moniker="tester", coins=5000, land=500, nobles=5, grain=0, shipyards=0,
                       horses=2, serfs=1000, joustwin=0)
    other = MagicMock(moniker="other", nobles=2)  # attacker has 5: the archive win branch, which rolls
    args = argparse.Namespace(debug=False)
    captured = []
    with patch.object(joust.bank, "BankService", return_value=bank), \
         patch.object(joust.util, "diceroll", return_value=roll), \
         patch.object(joust.io, "inputboolean", return_value=True), \
         patch.object(joust.io, "echo", side_effect=lambda *a, **k: captured.append(str(a[0]) if a else "")):
        joust.main(args, player=player, otherplayer=other, pool=MagicMock())
    return player, captured


def test_a_refused_credit_reports_no_gain():
    bank = MagicMock()
    bank.add_funds.return_value = {"success": False, "message": "no"}
    bank.get_balance.return_value = 5000
    _, out = _run(3, bank)
    assert not any("1000 coins" in line and "gained" in line for line in out)


def test_an_accepted_credit_reports_the_gain():
    bank = MagicMock()
    bank.add_funds.return_value = {"success": True}
    bank.get_balance.return_value = 6000
    _, out = _run(3, bank)
    assert any("gained" in line and "1000 coins" in line for line in out)


def test_a_refused_debit_reports_no_loss():
    bank = MagicMock()
    bank.remove_funds.return_value = {"success": False, "message": "no"}
    bank.get_balance.return_value = 5000
    _, out = _run(4, bank)
    assert not any("lost" in line and "1000 coins" in line for line in out)
