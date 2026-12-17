"""The Iron Works: the town shop that sells cannons and cannonballs (key I).

Pure stock and cost rules. Prices come from the database (shop.__shop_item); the seed is tested separately.
"""

import importlib
import json

works = importlib.import_module("empyre.town.ironworks.service")
town = importlib.import_module("empyre.town.main")


def cfg(tmp_path, **sections):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps(sections), encoding="utf-8")
    return str(p)


def test_the_iron_works_is_on_key_i_and_the_old_cannonball_key_is_gone():
    keys = {key: target for key, _t, target in town.TOWN_MENU}
    assert keys.get("I") == "ironworks.main"
    assert "B" not in keys


def test_the_iron_works_menu_option_is_built():
    opts = {o.letter: o for o in town.town_menu_options(lambda *a, **k: None)}
    assert opts["I"].module_path == "ironworks.main"
    assert "Iron Works" in opts["I"].label
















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
    assert works.restock_count(stock=2, count=5, sysop=True) == 7


def test_a_non_sysop_cannot_restock():
    try:
        works.restock_count(stock=2, count=5, sysop=False)
    except PermissionError:
        return
    raise AssertionError("only a sysop may restock")


def test_a_restock_must_be_at_least_one():
    try:
        works.restock_count(stock=2, count=0, sysop=True)
    except ValueError:
        return
    raise AssertionError("restock must add at least one")








def test_a_restock_purchase_pays_the_player_count_times_the_buy_price():
    assert works.buy_cost(count=4, price=25) == 100


def test_the_shop_cannot_buy_more_than_it_can_pay_for():
    assert works.can_buy_from_player(shop_coins=99, cost=100) is False
    assert works.can_buy_from_player(shop_coins=100, cost=100) is True


def test_a_buy_from_a_player_adds_to_stock():
    assert works.add_stock(stock=5, count=3) == 8


def test_a_buy_from_a_player_must_be_at_least_one():
    try:
        works.add_stock(stock=5, count=0)
    except ValueError:
        return
    raise AssertionError("buying zero must be refused")
