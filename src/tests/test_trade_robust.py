"""lib.trade must not lose stock or coins, and must not write a bad state.

The bank is replaced by a fake, so nothing reaches a database. Each test is one fault found in review:
- a bank exception after the stock was already changed must put the stock back;
- selling more than is held must be refused, not written as a negative stock;
- a sysop edit with no number must not crash, and must leave the value alone;
- an item not for sale must not touch the bank.
"""

import argparse
from unittest.mock import MagicMock, patch

import pytest

from empyre.lib import trade


@pytest.fixture
def args():
    return argparse.Namespace(debug=False, trade_fee=0, databasename="zoid6test")


def _player(stock=5, coins=100000):
    player = MagicMock()
    player.moniker = "tester"
    player.coins = coins
    player.foundries = stock
    player.resources = {"foundries": {"value": stock}}

    def getresource(name, **kw):
        if name == "foundries":
            return {"value": player.foundries, "singular": "foundry", "plural": "foundries", "name": "foundries"}
        return {"singular": "coin", "plural": "coins", "name": "coins", "emoji": ":moneybag:"}

    player.getresource.side_effect = getresource
    return player


class FakeBank:
    """A bank that succeeds unless told otherwise. Records every call."""

    def __init__(self, args, *, remove=None, add=None, raise_on=None):
        self.remove = remove or {"success": True}
        self.add = add or {"success": True}
        self.raise_on = raise_on
        self.calls = []

    def remove_funds(self, *a, **k):
        self.calls.append(("remove", a))
        if self.raise_on == "remove":
            raise RuntimeError("bank is down")
        return self.remove

    def add_funds(self, *a, **k):
        self.calls.append(("add", a))
        if self.raise_on == "add":
            raise RuntimeError("bank is down")
        return self.add

    def get_balance(self, moniker):
        return 0


def _run(args, player, keys, bank, inputs=()):
    feed = iter(keys)
    values = iter(inputs)
    with patch("empyre.lib.setbottombar"), \
         patch("empyre.lib.member.checkflag", return_value=True), \
         patch("empyre.lib.bank.BankService", return_value=bank), \
         patch("empyre.lib.io.inputchar", side_effect=lambda *a, **k: next(feed)), \
         patch("empyre.lib.io.inputinteger", side_effect=lambda *a, **k: next(values)), \
         patch("empyre.lib.io.echo"):
        trade(args, player, "foundries", price=2000)


def test_buying_with_a_bank_exception_puts_the_stock_back(args):
    """Stock is raised before the bank call. If the bank raises, the stock must return to what it was."""
    player = _player(stock=5)
    bank = FakeBank(args, raise_on="remove")
    with pytest.raises(RuntimeError):
        _run(args, player, keys=["B"], bank=bank, inputs=[2])
    assert player.foundries == 5, "a failed purchase must not leave extra stock"


def test_selling_more_than_held_is_refused(args):
    """Selling 10 when only 5 are held must not write a negative stock."""
    player = _player(stock=5)
    bank = FakeBank(args)
    _run(args, player, keys=["S", "C"], bank=bank, inputs=[10])
    assert player.foundries >= 0
    assert player.foundries == 5
    assert not any(c[0] == "add" for c in bank.calls), "no sale, so no credit"


def test_a_sell_with_a_bank_exception_puts_the_stock_back(args):
    player = _player(stock=5)
    bank = FakeBank(args, raise_on="add")
    with pytest.raises(RuntimeError):
        _run(args, player, keys=["S"], bank=bank, inputs=[2])
    assert player.foundries == 5


def test_a_sysop_edit_with_no_number_keeps_the_value(args):
    player = _player(stock=5)
    bank = FakeBank(args)
    _run(args, player, keys=["E", "C"], bank=bank, inputs=[None])
    assert player.foundries == 5


def test_an_item_not_for_sale_does_not_touch_the_bank(args):
    player = _player(stock=5)
    bank = MagicMock()
    with patch("empyre.lib.setbottombar"), patch("empyre.lib.io.echo"), \
         patch("empyre.lib.bank.BankService", return_value=bank):
        trade(args, player, "foundries", price=None)
    bank.remove_funds.assert_not_called()
    bank.add_funds.assert_not_called()
    assert player.foundries == 5


def test_a_successful_purchase_adds_stock_and_debits_once(args):
    player = _player(stock=5)
    bank = FakeBank(args)
    _run(args, player, keys=["B", "C"], bank=bank, inputs=[2])
    assert player.foundries == 7
    assert [c[0] for c in bank.calls] == ["remove"]
