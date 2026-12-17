"""Iron Works item setup is delegated to the shared Shop item writer."""

from unittest.mock import MagicMock, patch

from empyre.town.ironworks import seed as ironworks_seed


def test_seed_uses_the_shared_shop_item_and_stock_writer():
    conn = MagicMock()
    items = {"cannons": {"price": 50, "buyprice": 25, "stock": 4}}
    with patch("bbsengine6.shop.items.ensure_items") as ensure:
        ironworks_seed.write_items(conn, items, args="args", shop="ironworks")
    ensure.assert_called_once_with("args", conn, "ironworks", items)


def test_shop_item_seed_payload_does_not_mix_building_or_menu_location():
    items = ironworks_seed.seed_items
    import inspect
    source = inspect.getsource(items)
    assert "location" not in source
    assert "price" in source and "buyprice" in source and "stock" in source


def test_shared_seed_writer_does_not_define_or_write_empyre_shop_tables():
    import inspect
    source = inspect.getsource(ironworks_seed.write_items)
    assert "empyre.__shop_item" not in source
    assert "empyre.__shop_storage" not in source
