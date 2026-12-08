"""The office's O assigns the shop owner. Sysop only (handbook/todo/office-assign-owner.md)."""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

office = importlib.import_module("empyre.town.ironworks_office")


def test_o_is_in_the_office_letters_for_a_sysop():
    assert set(office.choice_letters(sysop=True, owner=False)) == set("RLIOX")


def test_o_is_not_in_the_office_letters_for_the_owner():
    assert set(office.choice_letters(sysop=False, owner=True)) == set("LIX")
