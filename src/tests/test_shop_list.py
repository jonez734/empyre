"""The shop's L (list) replaces V. Every player may open it. It shows item, sell price, and count, in that order; the
buy-back price, the owner line, and the accounting log are not in it."""

import importlib
from unittest.mock import MagicMock, patch

info = importlib.import_module("empyre.town.ironworks_info")
sm = importlib.import_module("empyre.town.ironworks_string_menu")


def test_l_is_offered_to_a_player_and_v_is_gone():
    letters = sm.choice_letters(sysop=False, owner=False)
    assert "L" in letters
    assert "V" not in letters


def test_l_is_offered_to_the_owner_and_a_sysop_too():
    assert "L" in sm.choice_letters(sysop=False, owner=True)
    assert "L" in sm.choice_letters(sysop=True, owner=False)


def test_a_row_shows_the_sell_price_before_the_count():
    rows = [{"itemmoniker": "cannons", "count": 4, "price": 50, "buyprice": 25}]
    line = [l for l in info.render_list(rows) if "cannons" in l][0]
    assert line.index("50") < line.index("4")


def test_the_list_omits_the_buyback_price_the_owner_and_the_ledger():
    rows = [{"itemmoniker": "cannons", "count": 4, "price": 50, "buyprice": 25}]
    text = "\n".join(info.render_list(rows))
    assert "25" not in text
    assert "Owner" not in text
    assert "Accounting" not in text


def test_l_opens_for_a_player_without_reading_the_owner_or_ledger():
    player = MagicMock(moniker="zz_p")
    with patch.object(info, "read_owner") as owner, patch.object(info, "read_ledger") as ledger, \
         patch.object(info, "read_inventory", return_value=[]), patch.object(info.io, "echo"):
        assert info.list_main(MagicMock(), player=player, pool=None) is True
    owner.assert_not_called()
    ledger.assert_not_called()
