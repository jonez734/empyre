"""The Iron Works: the town shop that sells cannons and cannonballs (key I).

Pure rules and the menu entry. Cannons are priced by town.cannon_price (default 50 coins); cannonballs by
town.cannonball_price (default 2 coins). Both are charged through the bank before any stock changes.
"""

import importlib
import json

works = importlib.import_module("empyre.town.ironworks")
town = importlib.import_module("empyre.town.main")


def cfg(tmp_path, **sections):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps(sections), encoding="utf-8")
    return str(p)


def test_the_iron_works_is_on_key_i_and_the_old_cannonball_key_is_gone():
    keys = {key: target for key, _t, target in town.TOWN_MENU}
    assert keys.get("I") == "ironworks_screen"
    assert "B" not in keys


def test_the_iron_works_menu_option_is_built():
    opts = {o.letter: o for o in town.town_menu_options(lambda *a, **k: None)}
    assert opts["I"].module_path == "ironworks_screen"
    assert "Iron Works" in opts["I"].label


def test_the_default_cannon_price_is_fifty(tmp_path):
    assert works.cannon_price(str(tmp_path / "none.json")) == 50


def test_the_cannon_price_is_read_from_config(tmp_path):
    assert works.cannon_price(cfg(tmp_path, town={"cannon_price": 80})) == 80


def test_a_cannon_price_below_one_falls_back_to_the_default(tmp_path):
    assert works.cannon_price(cfg(tmp_path, town={"cannon_price": 0})) == 50


def test_the_cannonball_price_still_comes_from_the_shared_key(tmp_path):
    assert works.ball_price(cfg(tmp_path, town={"cannonball_price": 3})) == 3


def test_buying_cannons_adds_them_to_the_stock():
    assert works.buy_cannons(count=2, have=5) == 7


def test_buying_zero_cannons_is_refused():
    try:
        works.buy_cannons(count=0, have=5)
    except ValueError:
        return
    raise AssertionError("zero cannons must be refused")


def test_the_starting_stock_is_read_from_config(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"town": {"ironworks": {"start_cannons": 12, "start_cannonballs": 300}}}), encoding="utf-8")
    assert works.starting_stock(str(p)) == {"cannons": 12, "cannonballs": 300}


def test_the_starting_stock_defaults_to_none(tmp_path):
    assert works.starting_stock(str(tmp_path / "none.json")) == {"cannons": 0, "cannonballs": 0}


def test_a_negative_starting_stock_is_refused_and_taken_as_zero(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"town": {"ironworks": {"start_cannons": -4}}}), encoding="utf-8")
    assert works.starting_stock(str(p))["cannons"] == 0


def test_a_sale_is_allowed_when_stock_covers_it():
    assert works.can_sell(stock=10, count=10) is True


def test_a_sale_larger_than_stock_is_refused():
    assert works.can_sell(stock=9, count=10) is False


def test_stock_after_a_sale_is_depleted_by_the_count():
    assert works.deplete(stock=10, count=4) == 6


def test_stock_cannot_go_below_zero():
    try:
        works.deplete(stock=3, count=4)
    except ValueError:
        return
    raise AssertionError("depleting past zero must be refused")


def test_a_sysop_can_restock():
    assert works.restock(stock=2, count=5, sysop=True) == 7


def test_a_non_sysop_cannot_restock():
    try:
        works.restock(stock=2, count=5, sysop=False)
    except PermissionError:
        return
    raise AssertionError("only a sysop may restock")


def test_a_restock_must_be_at_least_one():
    try:
        works.restock(stock=2, count=0, sysop=True)
    except ValueError:
        return
    raise AssertionError("restock must add at least one")
