"""The office is a submenu of the shop, opened with O by a sysop or the owner. It holds R (restock, sysop only), L
(accounting log, sysop and owner), I (detailed inventory, sysop and owner), and X (back to the shop)."""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sm = importlib.import_module("empyre.town.ironworks_string_menu")
office = importlib.import_module("empyre.town.ironworks_office")


def test_o_is_offered_to_a_sysop_and_the_owner_only():
    assert "O" in sm.choice_letters(sysop=True, owner=False)
    assert "O" in sm.choice_letters(sysop=False, owner=True)
    assert "O" not in sm.choice_letters(sysop=False, owner=False)


def test_restock_is_no_longer_on_the_shop_top_level():
    assert "R" not in sm.choice_letters(sysop=True, owner=False)


def test_the_office_letters_for_a_sysop():
    assert set(office.choice_letters(sysop=True, owner=False)) == set("RLIOX")


def test_the_office_letters_for_the_owner_have_no_restock():
    letters = office.choice_letters(sysop=False, owner=True)
    assert "R" not in letters
    assert set(letters) == set("LIX")


def test_a_player_who_is_neither_is_refused_before_any_figure_is_read():
    player = SimpleNamespace(moniker="zz_rando")
    with patch.object(office.member, "checkflag", return_value=False), \
         patch.object(office.ironworks_info, "read_owner", return_value="zz_owner") as owner, \
         patch.object(office.ironworks_info, "read_ledger") as ledger, \
         patch.object(office.ironworks_info, "read_inventory") as inventory, patch.object(office.io, "echo"):
        ok = office.office_main(MagicMock(), player=player, pool=None)
    assert ok is False
    ledger.assert_not_called()
    inventory.assert_not_called()


def test_the_ledger_option_shows_the_accounting_log():
    player = SimpleNamespace(moniker="zz_owner")
    answers = iter(["L", "X"])
    with patch.object(office.member, "checkflag", return_value=False), \
         patch.object(office.ironworks_info, "read_owner", return_value="zz_owner"), \
         patch.object(office.ironworks_info, "read_ledger", return_value=[]) as ledger, \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, pool=None)
    ledger.assert_called_once()


def test_the_detailed_inventory_option_is_offered_and_runs():
    player = SimpleNamespace(moniker="zz_owner")
    answers = iter(["I", "X"])
    with patch.object(office.member, "checkflag", return_value=False), \
         patch.object(office.ironworks_info, "read_owner", return_value="zz_owner"), \
         patch.object(office, "detailed_inventory", return_value=None) as detail, \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, pool=None)
    detail.assert_called_once()
