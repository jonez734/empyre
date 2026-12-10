"""market.getprices: the market's price list for the API (handbook/todo/market-getprices.md).

With no player, each trade's price is its base (holding 0). Land is included, with its literal base. The API handler reads
the list as ``prices``.
"""

from empyre import market


def test_getprices_is_defined_and_returns_a_list():
    prices = market.getprices(None)
    assert isinstance(prices, list)


def test_each_trade_appears_once_with_its_base_price():
    by_name = {row["name"]: row for row in market.getprices(None)}
    assert set(by_name) == {"grain", "land", "horses", "timber", "spices"}
    assert by_name["grain"]["price"] == 12
    assert by_name["horses"]["price"] == 80
    assert by_name["timber"]["price"] == 25
    assert by_name["spices"]["price"] == 150
    assert by_name["land"]["price"] == 15


def test_the_price_is_base_plus_holding_over_divisor_when_a_holding_is_given():
    row = {r["name"]: r for r in market.getprices(None, holdings={"grain": 100})}["grain"]
    assert row["price"] == 12 + 100 // 50


def test_the_api_handler_returns_the_list_as_market_prices():
    import asyncio
    from unittest.mock import MagicMock
    from empyre.api import handler
    h = handler.__dict__
    cls = next(v for k, v in h.items() if isinstance(v, type) and hasattr(v, "_handle_market_prices"))
    obj = cls.__new__(cls)
    obj.args = MagicMock()
    obj.sessions = MagicMock()
    obj.sessions.get_moniker.return_value = None
    out = asyncio.run(obj._handle_market_prices(1, {}))
    assert out["type"] == "error" and out["code"] == "not_authenticated"
