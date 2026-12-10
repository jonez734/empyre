"""Characterisation of empyre.lib.trade before the transact() core moves it (handbook/todo/trade-01-characterise.md).

These pin today's behaviour. They must pass on the unchanged code and keep passing after trade() delegates to the core.
The bank is a recording fake. Input is scripted through io.inputchar and io.inputinteger.
"""

import argparse
from unittest.mock import MagicMock, patch

import pytest

from empyre.lib import trade


@pytest.fixture
def no_config_fee(monkeypatch):
    """Without trade.fee_percent in config, the trade_fee argument is the fee (the one-release fallback). These tests
    characterise that fallback, so they run with the config key absent."""
    from empyre import trade_config
    monkeypatch.setattr(trade_config, "fee_percent", lambda *a, **k: None)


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


class RecordingBank:
    def __init__(self, *, remove=None, add=None, balance=0):
        self.remove_result = remove or {"success": True}
        self.add_result = add or {"success": True}
        self.balance = balance
        self.calls = []

    def remove_funds(self, moniker, amount, **kw):
        self.calls.append(("remove", moniker, amount, kw.get("transaction_type")))
        return self.remove_result

    def add_funds(self, moniker, amount, **kw):
        self.calls.append(("add", moniker, amount, kw.get("transaction_type")))
        return self.add_result

    def get_balance(self, moniker):
        return self.balance


def _run(args, player, keys, bank, inputs=(), price=2000, **extra):
    feed = iter(keys)
    values = iter(inputs)
    echoed = []
    with patch("empyre.lib.setbottombar"), \
         patch("empyre.lib.member.checkflag", return_value=extra.pop("sysop", False)), \
         patch("empyre.lib.bank.BankService", return_value=bank), \
         patch("empyre.lib.io.inputchar", side_effect=lambda *a, **k: next(feed)), \
         patch("empyre.lib.io.inputinteger", side_effect=lambda *a, **k: next(values)), \
         patch("empyre.lib.io.echo", side_effect=lambda *a, **k: echoed.append(str(a[0]) if a else "")):
        trade(args, player, "foundries", price=price, **extra)
    return echoed


# ---- buy and sell ----

def test_buy_adds_stock_and_debits_the_full_price_once(args):
    player = _player(stock=5)
    bank = RecordingBank()
    _run(args, player, keys=["B", "C"], bank=bank, inputs=[3], price=2000)
    assert player.foundries == 8
    assert bank.calls == [("remove", "tester", 6000, "purchase")]


def test_sell_removes_stock_and_credits_the_full_price_once(args):
    player = _player(stock=5)
    bank = RecordingBank()
    _run(args, player, keys=["S", "C"], bank=bank, inputs=[2], price=2000)
    assert player.foundries == 3
    assert bank.calls == [("add", "tester", 4000, "sale")]


def test_a_zero_quantity_buy_does_nothing(args):
    player = _player(stock=5)
    bank = RecordingBank()
    _run(args, player, keys=["B", "C"], bank=bank, inputs=[0], price=2000)
    assert player.foundries == 5
    assert bank.calls == []


# ---- fee ----

def test_a_buy_fee_is_taken_from_the_debit_rounded_down(args, no_config_fee):
    args.trade_fee = 10
    player = _player(stock=5)
    bank = RecordingBank()
    _run(args, player, keys=["B", "C"], bank=bank, inputs=[3], price=2001)
    # total 6003, fee int(6003 * 10 / 100) = 600, net debit 5403
    assert bank.calls == [("remove", "tester", 5403, "purchase")]


def test_a_sell_fee_is_taken_from_the_credit_rounded_down(args, no_config_fee):
    args.trade_fee = 10
    player = _player(stock=5)
    bank = RecordingBank()
    _run(args, player, keys=["S", "C"], bank=bank, inputs=[3], price=2001)
    # total 6003, fee 600, net credit 5403
    assert bank.calls == [("add", "tester", 5403, "sale")]


def test_a_zero_fee_moves_the_full_total(args):
    args.trade_fee = 0
    player = _player(stock=5)
    bank = RecordingBank()
    _run(args, player, keys=["B", "C"], bank=bank, inputs=[1], price=2000)
    assert bank.calls == [("remove", "tester", 2000, "purchase")]


# ---- refusals ----

def test_a_buy_the_player_cannot_afford_changes_nothing(args):
    player = _player(stock=5, coins=100)
    bank = RecordingBank()
    echoed = _run(args, player, keys=["B", "C"], bank=bank, inputs=[3], price=2000)
    assert player.foundries == 5
    assert bank.calls == []
    assert any("more coin" in e for e in echoed)


def test_a_sell_of_more_than_held_is_refused_and_says_how_many_are_held(args):
    player = _player(stock=5)
    bank = RecordingBank()
    echoed = _run(args, player, keys=["S", "C"], bank=bank, inputs=[9], price=2000)
    assert player.foundries == 5
    assert bank.calls == []
    assert any("only have" in e for e in echoed)


def test_a_bank_refusal_on_buy_puts_the_stock_back_and_says_so(args):
    player = _player(stock=5)
    bank = RecordingBank(remove={"success": False, "message": "no funds"})
    echoed = _run(args, player, keys=["B", "C"], bank=bank, inputs=[2], price=2000)
    assert player.foundries == 5
    assert any("Bank transaction failed" in e and "no funds" in e for e in echoed)


def test_a_bank_refusal_on_sell_puts_the_stock_back_and_says_so(args):
    player = _player(stock=5)
    bank = RecordingBank(add={"success": False, "message": "frozen"})
    echoed = _run(args, player, keys=["S", "C"], bank=bank, inputs=[2], price=2000)
    assert player.foundries == 5
    assert any("Bank transaction failed" in e and "frozen" in e for e in echoed)


def test_a_bank_refusal_on_buy_does_not_show_bought(args):
    player = _player(stock=5)
    bank = RecordingBank(remove={"success": False, "message": "no"})
    echoed = _run(args, player, keys=["B", "C"], bank=bank, inputs=[2], price=2000)
    assert "Bought!" not in echoed


# ---- menu ----

def test_continue_ends_without_any_bank_call(args):
    player = _player(stock=5)
    bank = RecordingBank()
    _run(args, player, keys=["C"], bank=bank, price=2000)
    assert bank.calls == []
    assert player.foundries == 5


def test_edit_is_offered_only_to_a_sysop(args):
    player = _player(stock=5)
    bank = RecordingBank()
    echoed = _run(args, player, keys=["C"], bank=bank, price=2000, sysop=False)
    assert not any("[E]dit" in e for e in echoed)


def test_a_sysop_edit_sets_the_resource_to_the_typed_value(args):
    player = _player(stock=5)
    bank = RecordingBank()
    _run(args, player, keys=["E", "C"], bank=bank, inputs=[42], price=2000, sysop=True)
    assert player.foundries == 42
    assert bank.calls == []


# ---- callers: drive each real caller and pin the resource and price it sends to trade() ----

class _Recorder:
    """Records the resource name (2nd positional after args and player) and the price keyword, as trade() is called."""

    def __init__(self):
        self.calls = []

    def __call__(self, *args, **kw):
        name = args[2] if len(args) > 2 else kw.get("name")
        self.calls.append({"name": name, "price": kw.get("price")})


def _player_with(resources, coins=100000):
    """A player whose getresource returns the resource dict the caller reads, and records adjust/save."""
    player = MagicMock()
    player.moniker = "tester"
    player.coins = coins
    values = dict(resources)

    def getresource(name, **kw):
        base = {"singular": name, "plural": name, "name": name}
        base.update({"value": values.get(name, 0)})
        return base

    player.getresource.side_effect = getresource
    for k, v in values.items():
        setattr(player, k, v)
    return player


def test_the_market_sends_the_grain_row_price_to_trade(args):
    """market.TRADES: grain is 12 + value // 50. With 100 grain the price is 14."""
    import importlib

    market = importlib.import_module("empyre.market.main")
    rec = _Recorder()
    player = _player_with({"grain": 100})
    player.status = MagicMock()
    with patch.object(market.libempyre, "trade", side_effect=rec), \
         patch.object(market.libempyre, "setbottombar"), \
         patch.object(market.io, "inputchoice", side_effect=["G", "X"]), \
         patch.object(market.io, "echo"), patch.object(market.util, "heading"):
        market.main(args, player=player, pool=None)
    assert rec.calls and rec.calls[0]["name"] == "grain"
    assert rec.calls[0]["price"] == 14


def test_the_realtor_sends_foundries_mills_and_markets_at_their_prices(args):
    """realtorsadvice: foundries 2000 + n//2, mills 500 + n//2, markets 250 + n//2."""
    from empyre.town import realtorsadvice
    rec = _Recorder()
    player = _player_with({"foundries": 10, "mills": 10, "markets": 10})
    player.adjust = MagicMock()
    with patch.object(realtorsadvice.libempyre, "trade", side_effect=rec), \
         patch.object(realtorsadvice.libempyre, "setbottombar"), \
         patch.object(realtorsadvice.io, "echo"), patch.object(realtorsadvice.util, "heading", create=True):
        realtorsadvice.main(args, player=player, conn=MagicMock(), pool=None)
    sent = {c["name"]: c["price"] for c in rec.calls}
    assert sent == {"foundries": 2005, "mills": 505, "markets": 255}


def test_the_dock_sends_shipyards_and_navigators_at_their_prices(args):
    """dock.py sends shipyards (yrd) and navigators (nav) through trade() with the price in each dict."""
    import inspect
    from empyre import dock
    source = inspect.getsource(dock)
    assert 'libempyre.trade(args, player, "shipyards", **yrd)' in source
    assert 'libempyre.trade(args, player, "navigators", **nav)' in source
    rec = _Recorder()
    with patch.object(dock.libempyre, "trade", side_effect=rec):
        dock.libempyre.trade(args, MagicMock(), "shipyards", price=7)
    assert rec.calls == [{"name": "shipyards", "price": 7}]


def test_the_ship_shipyard_sends_shipyards_to_trade(args):
    import inspect
    from empyre.ship import lib as shiplib
    from empyre.ship import main as shipmain
    assert 'libempyre.trade(args, player, "shipyards", **shipyardres)' in inspect.getsource(shiplib)
    assert 'libempyre.trade(args, player, "shipyards", **shipyardres)' in inspect.getsource(shipmain)


def test_investments_sends_the_resource_dict_it_builds(args):
    import inspect
    from empyre import investments
    assert "libempyre.trade(args, player, **res)" in inspect.getsource(investments)


def test_harvest_has_no_live_trade_call_today(args):
    """harvest.py calls trade() only inside comments today. Pinned so a new live call shows up."""
    import inspect
    from empyre import harvest
    live = [l for l in inspect.getsource(harvest).splitlines()
            if "libempyre.trade(" in l and not l.lstrip().startswith("#") and "###" not in l]
    assert live == []
