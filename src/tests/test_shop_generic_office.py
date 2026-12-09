"""empyre/shop/office.py: the office for any shop, by moniker. Access is a sysop, or the shop's owner, decided before any
figure is read. It names no shop."""

import importlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

office = importlib.import_module("empyre.shop.office")
SRC = Path(office.__file__).read_text(encoding="utf-8")


def _no_db():
    """The office opens one connection for its checks. These tests check access and dispatch, so the connection is a
    stub; the reads it would make are patched where they are used."""
    conn = MagicMock()
    return patch.object(office.database, "connect", return_value=MagicMock(__enter__=lambda s: conn, __exit__=lambda *a: False))


def test_the_module_names_no_shop():
    assert "ironworks" not in SRC
    assert "barbarians" not in SRC


def test_the_letters_by_role():
    assert set(office.choice_letters(sysop=True)) == set("RLIOX")
    assert set(office.choice_letters(sysop=False)) == set("LIX")


def test_a_stranger_is_refused_before_any_figure_is_read():
    player = SimpleNamespace(moniker="zz_rando")
    with _no_db(), patch.object(office.member, "checkflag", return_value=False), \
         patch.object(office.record, "owner", return_value="zz_owner"), \
         patch.object(office.stock, "count") as count, patch.object(office.io, "echo"):
        assert office.office_main(MagicMock(), player=player, shop="market", pool=None) is False
    count.assert_not_called()


def test_the_owner_of_the_named_shop_is_admitted():
    player = SimpleNamespace(moniker="zz_owner")
    answers = iter(["X"])
    with _no_db(), patch.object(office.member, "checkflag", return_value=False), \
         patch.object(office.record, "owner", return_value="zz_owner"), \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(office.io, "echo"):
        assert office.office_main(MagicMock(), player=player, shop="market", pool=None) is True


def test_a_sysop_is_admitted_without_reading_the_owner():
    player = SimpleNamespace(moniker="zz_sysop")
    answers = iter(["X"])
    with _no_db(), patch.object(office.member, "checkflag", return_value=True), \
         patch.object(office.record, "owner") as owner, \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, shop="market", pool=None)
    owner.assert_not_called()


def test_the_shop_argument_is_the_one_read_for_the_owner():
    player = SimpleNamespace(moniker="zz_owner")
    answers = iter(["X"])
    with _no_db(), patch.object(office.member, "checkflag", return_value=False), \
         patch.object(office.record, "owner", return_value="zz_owner") as owner, \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, shop="market", pool=None)
    assert owner.call_args.args[1] == "market"


def test_l_prints_the_shops_accounting_log():
    from bbsengine6.shop import ledger as ledger_mod
    player = SimpleNamespace(moniker="zz_sysop")
    answers = iter(["L", "X"])
    with _no_db(), patch.object(office.member, "checkflag", return_value=True), \
         patch.object(ledger_mod, "entries", return_value=[]) as entries, \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, shop="market", pool=None)
    entries.assert_called_once()
    assert entries.call_args.args[1] == "market"


def test_r_restocks_the_named_shop_for_a_sysop():
    from empyre.shop import restock as restock_mod
    player = SimpleNamespace(moniker="zz_sysop")
    answers = iter(["R", "X"])
    with _no_db(), patch.object(office.member, "checkflag", return_value=True), \
         patch.object(restock_mod, "add", return_value={"success": True, "message": "ok"}) as add, \
         patch.object(office, "ask_restock", return_value=("grain", 5)), \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, shop="market", pool=None)
    assert add.call_args.args[1] == "market"
    assert add.call_args.args[2] == "grain"
    assert add.call_args.args[3] == 5


def test_r_is_not_offered_to_the_owner():
    assert "R" not in office.choice_letters(sysop=False)


def test_the_owner_prompt_completes_over_the_empyre_player_records():
    """O asks for the owner moniker with completion over empyre.__player, as the retired Iron Works office did."""
    from bbsengine6.io.completemoniker import completemoniker as CompleteMoniker
    player = SimpleNamespace(moniker="zz_sysop")
    answers = iter(["O", "X"])
    with _no_db(), patch.object(office.member, "checkflag", return_value=True), \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(office.io, "inputstring", return_value="") as ask, \
         patch.object(office.shop_owner, "clear", return_value={"success": True, "message": "ok"}), \
         patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, shop="market", pool=None)
    completer = ask.call_args.kwargs["completer"]
    assert isinstance(completer, CompleteMoniker)
    assert completer.table == "empyre.player"
    assert completer.columns == ["moniker"]


def test_a_blank_owner_answer_clears_the_owner_through_the_shop_owner_module():
    player = SimpleNamespace(moniker="zz_sysop")
    answers = iter(["O", "X"])
    with _no_db(), patch.object(office.member, "checkflag", return_value=True), \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(office.io, "inputstring", return_value=""), \
         patch.object(office.shop_owner, "clear", return_value={"success": True, "message": "cleared"}) as clear, \
         patch.object(office.shop_owner, "assign") as assign, patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, shop="market", pool=None)
    clear.assert_called_once()
    assign.assert_not_called()


def test_a_name_assigns_the_owner_through_the_shop_owner_module_as_a_sysop():
    player = SimpleNamespace(moniker="zz_sysop")
    answers = iter(["O", "X"])
    with _no_db(), patch.object(office.member, "checkflag", return_value=True), \
         patch.object(office.io, "inputchoice", side_effect=lambda *a, **k: next(answers)), \
         patch.object(office.io, "inputstring", return_value="zz_new_owner"), \
         patch.object(office.shop_owner, "assign", return_value={"success": True, "message": "owned"}) as assign, \
         patch.object(office.shop_owner, "clear") as clear, patch.object(office.io, "echo"):
        office.office_main(MagicMock(), player=player, shop="market", pool=None)
    assign.assert_called_once()
    assert assign.call_args.args[1] == "market"
    assert assign.call_args.args[2] == "zz_new_owner"
    assert assign.call_args.kwargs["sysop"] is True
    clear.assert_not_called()
