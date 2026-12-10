"""The buy and sell flow asks for a confirmation on the total. Only a yes reaches the transaction."""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

menu = importlib.import_module("empyre.town.ironworks.string_menu")
PLAYER = SimpleNamespace(moniker="zz_p")


def _quote(unit=50, count=2):
    """The shape item_quote returns: the unit price and the total for the count."""
    return {"unit": unit, "total": unit * count}


def test_buy_quotes_the_sale_price_and_asks_before_transacting():
    with patch.object(menu, "inputshopitemname", return_value="cannons"), \
         patch.object(menu, "ask_count", return_value=2), \
         patch.object(menu, "item_quote", return_value=_quote(50, 2)), \
         patch.object(menu, "confirm_sale", return_value=True) as confirm, \
         patch.object(menu.cannonball_db, "buy_item", return_value={"success": True, "message": "ok"}) as buy:
        menu._buy(MagicMock(), PLAYER, pool=None)
    confirm.assert_called_once()
    assert confirm.call_args.args == ("cannons", 2, 50, 100, "buy")
    buy.assert_called_once()


def test_a_no_on_buy_never_transacts():
    with patch.object(menu, "inputshopitemname", return_value="cannons"), \
         patch.object(menu, "ask_count", return_value=2), \
         patch.object(menu, "item_quote", return_value=_quote(50, 2)), \
         patch.object(menu, "confirm_sale", return_value=False), \
         patch.object(menu.cannonball_db, "buy_item") as buy, patch.object(menu.io, "echo"):
        menu._buy(MagicMock(), PLAYER, pool=None)
    buy.assert_not_called()


def test_sell_quotes_the_buyback_price_and_asks_before_transacting():
    with patch.object(menu, "inputshopitemname", return_value="cannons"), \
         patch.object(menu, "ask_count", return_value=3), \
         patch.object(menu, "item_quote", return_value=_quote(25, 3)), \
         patch.object(menu, "confirm_sale", return_value=True) as confirm, \
         patch.object(menu.cannonball_db, "sell_item", return_value={"success": True, "message": "ok"}) as sell:
        menu._sell(MagicMock(), PLAYER, pool=None)
    assert confirm.call_args.args == ("cannons", 3, 25, 75, "sell")
    sell.assert_called_once()


def test_a_no_on_sell_never_transacts():
    with patch.object(menu, "inputshopitemname", return_value="cannons"), \
         patch.object(menu, "ask_count", return_value=3), \
         patch.object(menu, "item_quote", return_value=_quote(25, 3)), \
         patch.object(menu, "confirm_sale", return_value=False), \
         patch.object(menu.cannonball_db, "sell_item") as sell, patch.object(menu.io, "echo"):
        menu._sell(MagicMock(), PLAYER, pool=None)
    sell.assert_not_called()


def test_a_cancelled_count_never_quotes_or_transacts():
    with patch.object(menu, "inputshopitemname", return_value="cannons"), \
         patch.object(menu, "ask_count", return_value=None), \
         patch.object(menu.cannonball_db, "buy_item") as buy, patch.object(menu.io, "echo"):
        menu._buy(MagicMock(), PLAYER, pool=None)
    buy.assert_not_called()
