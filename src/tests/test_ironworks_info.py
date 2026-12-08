"""The Iron Works info screen: inventory and accounting, for a sysop or the shop's owner only.

Access is decided before any figure is read. A non-sysop who is not the owner gets a refusal and no data.
"""

import importlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

info = importlib.import_module("empyre.town.ironworks_info")


def test_a_sysop_may_view_the_info_screen():
    with patch.object(info.member, "checkflag", return_value=True):
        assert info.may_view(MagicMock(), moniker="zz_sysop", owner=None) is True


def test_the_owner_may_view_the_info_screen():
    with patch.object(info.member, "checkflag", return_value=False):
        assert info.may_view(MagicMock(), moniker="zz_owner", owner="zz_owner") is True


def test_anyone_else_is_refused():
    with patch.object(info.member, "checkflag", return_value=False):
        assert info.may_view(MagicMock(), moniker="zz_rando", owner="zz_owner") is False


def test_no_owner_and_not_a_sysop_is_refused():
    with patch.object(info.member, "checkflag", return_value=False):
        assert info.may_view(MagicMock(), moniker="zz_rando", owner=None) is False


def test_access_is_decided_before_any_figure_is_read():
    """A refused player reads the owner (to decide) and nothing else: no inventory, no ledger."""
    with patch.object(info.member, "checkflag", return_value=False), \
         patch.object(info, "read_owner", return_value="zz_owner"), \
         patch.object(info, "read_inventory") as inv, patch.object(info, "read_ledger") as led, \
         patch.object(info.io, "echo"):
        ok = info.main(MagicMock(), player=SimpleNamespace(moniker="zz_rando"), pool=None)
    assert ok is False
    inv.assert_not_called()
    led.assert_not_called()


def test_the_inventory_lists_each_item_with_its_count():
    rows = [{"itemmoniker": "cannons", "count": 4}, {"itemmoniker": "cannonballs", "count": 10}]
    lines = info.render_inventory(rows)
    assert any("cannons" in l and "4" in l for l in lines)
    assert any("cannonballs" in l and "10" in l for l in lines)


def test_the_ledger_is_shown_newest_first():
    rows = [
        {"dateposted": "2026-01-01", "transactiontype": "cannon_sale", "amount": 50, "description": "a"},
        {"dateposted": "2026-03-01", "transactiontype": "cannonball_sale", "amount": 4, "description": "b"},
    ]
    lines = info.render_ledger(rows)
    assert lines.index(next(l for l in lines if "2026-03-01" in l)) < lines.index(next(l for l in lines if "2026-01-01" in l))


def test_an_empty_ledger_is_an_empty_log_not_an_error():
    assert info.render_ledger([]) == ["No transactions yet."]


def test_the_info_screen_is_offered_as_V_to_sysops_and_owner_only():
    menu = importlib.import_module("empyre.town.ironworks_menu")
    keys_sysop = {o.letter for o in menu.ironworks_options(lambda *a: None, sysop=True, owner=False)}
    keys_owner = {o.letter for o in menu.ironworks_options(lambda *a: None, sysop=False, owner=True)}
    keys_other = {o.letter for o in menu.ironworks_options(lambda *a: None, sysop=False, owner=False)}
    assert "V" in keys_sysop and "V" in keys_owner
    assert "V" not in keys_other


def test_the_menu_option_V_runs_the_info_screen():
    menu = importlib.import_module("empyre.town.ironworks_menu")
    with patch.object(info, "main", return_value=True) as run_info:
        menu.run_option(MagicMock(), SimpleNamespace(moniker="zz_sysop"), "V", pool=None)
    run_info.assert_called_once()


def test_the_screen_passes_the_owner_to_the_menu():
    """The Iron Works loop must offer V to the owner too, so it reads the owner before building the menu."""
    screen = importlib.import_module("empyre.town.ironworks_screen")
    src = Path(screen.__file__).read_text(encoding="utf-8")
    assert "owner=" in src and "read_owner" in src
