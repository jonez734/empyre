"""The info screen's inventory shows each item's sale price and buy-back price (handbook/todo/ironworks-confirm-price.md)."""

import importlib

info = importlib.import_module("empyre.town.ironworks_info")


def test_the_inventory_row_shows_the_sale_and_buyback_prices():
    rows = [{"itemmoniker": "cannons", "count": 4, "price": 50, "buyprice": 25}]
    text = "\n".join(info.render_inventory(rows))
    assert "cannons" in text
    assert "50" in text
    assert "25" in text


def test_the_inventory_header_names_both_price_columns():
    text = "\n".join(info.render_inventory([{"itemmoniker": "cannons", "count": 4, "price": 50, "buyprice": 25}]))
    assert "sell" in text.lower()
    assert "buy" in text.lower()


def test_an_item_with_no_price_shows_a_dash_not_zero():
    text = "\n".join(info.render_inventory([{"itemmoniker": "lanterns", "count": 1, "price": None, "buyprice": None}]))
    assert "lanterns" in text
    assert "-" in text


def test_the_inventory_query_joins_the_item_prices():
    import inspect
    src = inspect.getsource(info.read_inventory)
    assert "__shop_item" in src
    assert "price" in src and "buyprice" in src
