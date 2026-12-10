"""The market price API reports the caller's own prices (handbook/todo/api-market-holdings.md).

The handler takes the caller from the session, as the buy handler does, loads their player, and passes their holdings to
market.getprices, so the price matches the menu's scaled price.
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from empyre.api import handler


def _handler(moniker, resources):
    cls = next(v for v in vars(handler).values() if isinstance(v, type) and hasattr(v, "_handle_market_prices"))
    obj = cls.__new__(cls)
    obj.args = MagicMock()
    obj.sessions = MagicMock()
    obj.sessions.get_moniker.return_value = moniker
    player = SimpleNamespace(resources={k: {"value": v} for k, v in resources.items()})
    patcher = patch("empyre.player.load", return_value=player)
    patcher.start()
    obj._patcher = patcher
    return obj


def _prices(out):
    return {row["name"]: row["price"] for row in out["prices"]}


def test_a_player_holding_grain_sees_the_scaled_grain_price():
    obj = _handler("zz_api_p", {"grain": 100})
    out = asyncio.run(obj._handle_market_prices(1, {}))
    assert out["type"] == "market_prices"
    assert _prices(out)["grain"] == 12 + 100 // 50


def test_a_player_with_no_holdings_sees_the_base_prices():
    obj = _handler("zz_api_p", {})
    out = asyncio.run(obj._handle_market_prices(1, {}))
    assert _prices(out)["grain"] == 12
    assert _prices(out)["horses"] == 80


def test_an_unauthenticated_caller_is_refused():
    obj = _handler(None, {})
    out = asyncio.run(obj._handle_market_prices(1, {}))
    assert out["type"] == "error"
    assert out["code"] == "not_authenticated"
