"""The install seeds the shop from config, keyed by item name. Config seeds the database; the database wins once set.

A fresh install writes every item with its sale price, buy price, and starting stock. Items carry no hotkey: a key is
not shared item data. The items are the ones named in config, not a list fixed in code. A rerun leaves an existing
item untouched.
"""

import importlib
import json
from unittest.mock import MagicMock

seed = importlib.import_module("empyre.town.ironworks.seed")


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def test_the_seed_reads_every_item_named_in_config(tmp_path):
    p = tmp_path / "zoid6.json"
    write(p, {"ironworks": {"items": {
        "cannons": {"price": 50, "buyprice": 25, "stock": 12},
        "cannonballs": {"price": 2, "buyprice": 1, "stock": 300},
        "lanterns": {"price": 7, "buyprice": 3, "stock": 4},
    }}})
    items = seed.seed_items(source=str(p))
    assert set(items) == {"cannons", "cannonballs", "lanterns"}
    assert items["lanterns"] == {"price": 7, "buyprice": 3, "stock": 4}


def test_a_seeded_item_carries_no_hotkey(tmp_path):
    p = tmp_path / "zoid6.json"
    write(p, {"ironworks": {"items": {"cannons": {"price": 50, "stock": 1}}}})
    assert "hotkey" not in seed.seed_items(source=str(p))["cannons"]


def test_a_seed_item_with_no_price_is_refused_rather_than_guessed(tmp_path):
    p = tmp_path / "zoid6.json"
    write(p, {"ironworks": {"items": {"lanterns": {"stock": 4}}}})
    try:
        seed.seed_items(source=str(p))
    except ValueError as e:
        assert "lanterns" in str(e)
        return
    raise AssertionError("an item without a price must be refused")


def test_the_buy_price_is_the_ratio_of_the_sale_price_rounded_down_when_not_given(tmp_path):
    p = tmp_path / "zoid6.json"
    write(p, {"ironworks": {"buy_ratio": 0.5, "items": {"cannons": {"price": 51, "stock": 1}}}})
    assert seed.seed_items(source=str(p))["cannons"]["buyprice"] == 25


def test_the_seed_does_not_limit_the_number_of_items(tmp_path):
    """The old limit came from the hex hotkey alphabet. With no hotkey, any number of items seeds."""
    p = tmp_path / "zoid6.json"
    many = {f"item{i:02d}": {"price": 1, "stock": 1} for i in range(20)}
    write(p, {"ironworks": {"items": many}})
    assert len(seed.seed_items(source=str(p))) == 20


def test_an_existing_item_is_not_rewritten_by_the_seed():
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    seed.write_items(conn, {"cannons": {"price": 60, "buyprice": 30, "stock": 5}})
    sqls = [c.args[0] for c in cur.execute.call_args_list]
    assert any("on conflict (moniker) do nothing" in s for s in sqls)
    assert not any("on conflict (moniker) do update" in s for s in sqls)


def test_the_item_write_names_no_hotkey_column():
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    seed.write_items(conn, {"cannons": {"price": 60, "buyprice": 30, "stock": 5}})
    sqls = [c.args[0] for c in cur.execute.call_args_list]
    assert not any("hotkey" in s for s in sqls)


def test_a_missing_zoid6_json_seeds_no_items(tmp_path):
    assert seed.seed_items(source=str(tmp_path / "none.json")) == {}


def test_a_config_with_no_items_seeds_no_items(tmp_path):
    p = tmp_path / "zoid6.json"
    write(p, {"ironworks": {}})
    assert seed.seed_items(source=str(p)) == {}
