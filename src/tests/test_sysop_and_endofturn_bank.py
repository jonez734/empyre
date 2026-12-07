"""Bank refusals in the sysop coin set and the end of turn report are reported to the player.

The coin figure shown is the bank's balance, so a refused change must leave the balance and the message consistent.
"""

import argparse
import importlib
import inspect
from unittest.mock import MagicMock, patch

sysop = importlib.import_module("empyre.sysopoptions")
endofturn = importlib.import_module("empyre.endofturnreport")


def test_sysop_coin_changes_go_through_the_bank_check():
    assert "bank_transact(" in inspect.getsource(sysop)


def test_endofturn_report_bank_changes_go_through_the_bank_check():
    assert inspect.getsource(endofturn).count("bank_transact(") >= 2


def test_a_refused_sysop_credit_is_reported():
    bank = MagicMock()
    bank.get_balance.return_value = 100
    bank.add_funds.return_value = {"success": False, "message": "frozen"}
    player = MagicMock(moniker="t", coins=100, turncount=1)
    echoed = []
    with patch.object(sysop.bank, "BankService", return_value=bank), \
         patch.object(sysop.io, "inputinteger", side_effect=[1, 500]), \
         patch.object(sysop.io, "echo", side_effect=lambda *a, **k: echoed.append(str(a[0]) if a else "")), \
         patch.object(sysop.lib, "setbottombar"), \
         patch.object(sysop.util, "heading"):
        sysop.main(argparse.Namespace(debug=False), player=player, pool=MagicMock())
    assert any("frozen" in line for line in echoed), "the refusal must be shown to the sysop"
