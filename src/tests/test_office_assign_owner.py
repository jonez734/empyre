"""The office's O assigns the shop owner. Sysop only (handbook/todo/office-assign-owner.md)."""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

office = importlib.import_module("empyre.town.ironworks_office")


def test_o_is_in_the_office_letters_for_a_sysop():
    assert set(office.choice_letters(sysop=True, owner=False)) == set("RLIOX")


def test_o_is_not_in_the_office_letters_for_the_owner():
    assert set(office.choice_letters(sysop=False, owner=True)) == set("LIX")


def test_o_prompts_for_a_moniker_with_completion_over_the_player_records():
    from bbsengine6.io.completemoniker import completemoniker as CompleteMoniker
    fake_conn = MagicMock()
    with patch.object(office.database, "connect") as connect, \
         patch.object(office.io, "inputstring", return_value="") as ask, \
         patch.object(office, "clear_owner", return_value={"success": True, "message": "ok"}), \
         patch.object(office.io, "echo"):
        connect.return_value.__enter__.return_value = fake_conn
        office.assign_owner(MagicMock(), pool=None)
    completer = ask.call_args.kwargs["completer"]
    assert isinstance(completer, CompleteMoniker)
    assert completer.table == "empyre.player"
    assert completer.columns == ["moniker"]


def test_a_blank_answer_clears_the_owner():
    with patch.object(office.database, "connect"), \
         patch.object(office.io, "inputstring", return_value=""), \
         patch.object(office, "clear_owner", return_value={"success": True, "message": "cleared"}) as clear, \
         patch.object(office, "set_owner") as set_owner, patch.object(office.io, "echo"):
        office.assign_owner(MagicMock(), pool=None)
    clear.assert_called_once()
    set_owner.assert_not_called()


def test_a_name_assigns_the_owner_through_set_owner_as_a_sysop():
    with patch.object(office.database, "connect"), \
         patch.object(office.io, "inputstring", return_value="zz_new_owner"), \
         patch.object(office, "set_owner", return_value={"success": True, "message": "owned"}) as set_owner, \
         patch.object(office, "clear_owner") as clear, patch.object(office.io, "echo"):
        office.assign_owner(MagicMock(), pool=None)
    set_owner.assert_called_once()
    assert set_owner.call_args.args[1] == "zz_new_owner"
    assert set_owner.call_args.kwargs["sysop"] is True
    clear.assert_not_called()
