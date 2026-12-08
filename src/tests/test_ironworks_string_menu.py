"""The Iron Works top-level menu is a string menu: inputchoice over B, S, X, plus R (sysop) and V (owner or sysop).
B and S then ask for an item with inputshopitemname. X leaves. Nothing is read in key mode."""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sm = importlib.import_module("empyre.town.ironworks_string_menu")


def choices(sysop, owner):
    return sm.choice_letters(sysop=sysop, owner=owner)


def test_a_player_is_offered_buy_sell_and_leave():
    assert choices(sysop=False, owner=False) == "BSL?X"


def test_a_sysop_is_offered_restock_and_info():
    assert set(choices(sysop=True, owner=False)) == set("BSL?XR")


def test_the_owner_is_offered_info_but_not_restock():
    assert set(choices(sysop=False, owner=True)) == set("BSL?X")


def test_leave_ends_the_loop_without_asking_for_an_item():
    with patch.object(sm.io, "inputchoice", return_value="X"), \
         patch.object(sm, "inputshopitemname") as ask:
        sm.run_loop(MagicMock(), SimpleNamespace(moniker="zz_p"), sysop=False, owner=False, pool=None)
    ask.assert_not_called()


def test_buy_asks_for_an_item_then_buys_it_then_loops_until_leave():
    player = SimpleNamespace(moniker="zz_p")
    answers = iter(["B", "X"])
    with patch.object(sm.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(sm, "inputshopitemname", return_value="cannons") as ask, \
         patch.object(sm, "ask_count", return_value=2), \
         patch.object(sm, "item_quote", return_value={"unit": 50, "total": 100}), \
         patch.object(sm, "confirm_sale", return_value=True), \
         patch.object(sm.cannonball_db, "buy_item", return_value={"success": True, "message": "ok"}) as buy:
        sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
    ask.assert_called_once()
    buy.assert_called_once()
    assert buy.call_args.args[2] == "cannons"


def test_sell_asks_for_an_item_and_sells_it():
    player = SimpleNamespace(moniker="zz_p")
    answers = iter(["S", "X"])
    with patch.object(sm.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(sm, "inputshopitemname", return_value="cannonballs"), \
         patch.object(sm, "ask_count", return_value=5), \
         patch.object(sm, "item_quote", return_value={"unit": 25, "total": 125}), \
         patch.object(sm, "confirm_sale", return_value=True), \
         patch.object(sm.cannonball_db, "sell_item", return_value={"success": True, "message": "ok"}) as sell:
        sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
    assert sell.call_args.args[2] == "cannonballs"


def test_no_item_chosen_does_nothing_and_loops():
    player = SimpleNamespace(moniker="zz_p")
    answers = iter(["B", "X"])
    with patch.object(sm.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(sm, "inputshopitemname", return_value=None), \
         patch.object(sm.cannonball_db, "buy_item") as buy:
        sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
    buy.assert_not_called()


def test_the_choice_prompt_lists_only_the_letters_offered():
    with patch.object(sm.io, "inputchoice", return_value="X") as ic:
        sm.run_loop(MagicMock(), SimpleNamespace(moniker="zz_p"), sysop=False, owner=False, pool=None)
    assert ic.call_args.args[1] == "BSL?X"


def test_l_runs_the_list_for_a_player():
    player = SimpleNamespace(moniker="zz_p")
    answers = iter(["L", "X"])
    with patch.object(sm.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(sm.ironworks_info, "list_main", return_value=True) as list_main:
        sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
    list_main.assert_called_once()


def test_r_restocks_for_a_sysop():
    player = SimpleNamespace(moniker="zz_sysop")
    answers = iter(["R", "X"])
    with patch.object(sm.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(sm, "inputshopitemname", return_value="cannons"), \
         patch.object(sm, "ask_count", return_value=3), \
         patch.object(sm.cannonball_db, "restock_item", return_value={"success": True, "message": "ok"}) as restock:
        sm.run_loop(MagicMock(), player, sysop=True, owner=False, pool=None)
    restock.assert_called_once()
