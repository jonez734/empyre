"""The Iron Works economy keys (prices and starting stock) are read from zoid6.json, not empyre.json.

zoid6.json holds the shared economy: its bank_accounts section is the install allocation. The Iron Works prices and
starting stock are economy values too, so they sit in zoid6.json under ``ironworks``. empyre.json keeps game tuning.
"""

import importlib
import json

ironworks = importlib.import_module("empyre.town.ironworks")


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def test_the_prices_and_starting_stock_are_read_from_zoid6_json(tmp_path):
    zoid = tmp_path / "zoid6.json"
    write(zoid, {"ironworks": {"cannon_price": 60, "cannonball_price": 3,
                               "buy_cannon_price": 30, "buy_cannonball_price": 1,
                               "start_cannons": 12, "start_cannonballs": 300}})
    assert ironworks.cannon_price(source=str(zoid)) == 60
    assert ironworks.ball_price(source=str(zoid)) == 3
    assert ironworks.buy_price("cannons", source=str(zoid)) == 30
    assert ironworks.buy_price("cannonballs", source=str(zoid)) == 1
    assert ironworks.starting_stock(source=str(zoid)) == {"cannons": 12, "cannonballs": 300}


def test_empyre_json_no_longer_supplies_the_iron_works_keys(tmp_path):
    empyre = tmp_path / "empyre.json"
    write(empyre, {"town": {"cannon_price": 99, "ironworks": {"start_cannons": 99}}})
    missing = tmp_path / "zoid6.json"
    assert ironworks.cannon_price(source=str(missing)) == 50
    assert ironworks.starting_stock(source=str(missing)) == {"cannons": 0, "cannonballs": 0}


def test_missing_zoid6_json_uses_the_defaults(tmp_path):
    assert ironworks.cannon_price(source=str(tmp_path / "none.json")) == 50
