"""Cannonballs are bought from the town and stored on the player, then installed into a fort.

Pure rules (no database): the price comes from config, a purchase needs the coins, a purchase adds to the player's
stock, and an install moves balls from the player to a fort. Cannons may come with balls, per config.
"""

import importlib
import json

shop = importlib.import_module("empyre.town.ironworks")
fortlib = importlib.import_module("empyre.fort.lib")


def cfg(tmp_path, **sections):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps(sections), encoding="utf-8")
    return str(p)


def test_the_default_price_is_two_coins_a_ball(tmp_path):
    assert shop.ball_price(str(tmp_path / "none.json")) == 2


def test_the_price_is_read_from_config(tmp_path):
    assert shop.ball_price(source=cfg(tmp_path, ironworks={"cannonball_price": 5})) == 5


def test_a_price_below_one_is_refused_and_falls_back_to_the_default(tmp_path):
    assert shop.ball_price(source=cfg(tmp_path, ironworks={"cannonball_price": 0})) == 2


def test_the_cost_is_the_count_times_the_price():
    assert shop.cost(count=7, price=3) == 21


def test_a_purchase_needs_enough_coins():
    assert shop.can_afford(coins=20, cost=21) is False
    assert shop.can_afford(coins=21, cost=21) is True


def test_a_purchase_adds_balls_to_the_players_stock():
    stock = shop.buy(balls=4, have=10)
    assert stock == 14


def test_a_purchase_of_zero_or_less_is_refused():
    try:
        shop.buy(balls=0, have=10)
    except ValueError:
        return
    raise AssertionError("zero balls must be refused")


def test_cannons_come_with_no_balls_by_default(tmp_path):
    assert fortlib.balls_per_cannon(str(tmp_path / "none.json")) == 0


def test_cannons_come_with_balls_when_configured(tmp_path):
    assert fortlib.balls_per_cannon(cfg(tmp_path, fort={"cannonballs_per_cannon": 4})) == 4


def test_a_new_fort_gets_balls_with_its_cannons_when_configured(tmp_path):
    res = fortlib.new_fort_resources(starting=3, balls_per_cannon=4)
    assert res["cannons"]["value"] == 3
    assert res["cannonballs"]["value"] == 12


def test_a_new_fort_has_no_balls_by_default():
    res = fortlib.new_fort_resources(starting=3)
    assert res.get("cannonballs", {"value": 0})["value"] == 0


def test_installing_balls_moves_them_from_the_player_to_the_fort():
    player_balls, fort_balls = shop.install(player_balls=10, fort_balls=2, amount=6, cap=50)
    assert player_balls == 4
    assert fort_balls == 8


def test_a_fort_cannot_hold_more_balls_than_its_cap():
    player_balls, fort_balls = shop.install(player_balls=10, fort_balls=45, amount=10, cap=50)
    assert fort_balls == 50
    assert player_balls == 5


def test_an_install_cannot_take_more_than_the_player_has():
    try:
        shop.install(player_balls=3, fort_balls=0, amount=5, cap=50)
    except ValueError:
        return
    raise AssertionError("over-installing must be refused")
