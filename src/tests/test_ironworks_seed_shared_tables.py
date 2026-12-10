"""The Iron Works seed writes its items and stock to the shared shop tables (bbsengine6 shop schema), and never to the
retired empyre tables. The item has no location column: location belongs to the town row, empyre.__shop."""

import inspect

from empyre.town.ironworks import seed as ironworks_seed


def test_the_seed_writes_the_shared_item_and_stock_tables():
    src = inspect.getsource(ironworks_seed.write_items)
    assert "shop.__shop_item" in src
    assert "shop.__shop_storage" in src


def test_the_seed_does_not_write_the_retired_empyre_tables():
    src = inspect.getsource(ironworks_seed.write_items)
    assert "empyre.__shop_item" not in src
    assert "empyre.__shop_storage" not in src


def test_the_item_insert_has_no_location_column():
    src = inspect.getsource(ironworks_seed.write_items)
    insert = src[src.index("insert into shop.__shop_item"):src.index("on conflict (moniker)")]
    assert "location" not in insert
