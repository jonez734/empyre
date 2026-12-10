"""The Iron Works restock goes through bbsengine6.shop.restock, not a copy in cannonball_db.

Written before the change: the first run fails because the copy still exists and the screen calls it.
"""

import importlib
import inspect
from unittest.mock import MagicMock, patch

from bbsengine6.shop import restock as shared_restock


def test_cannonball_db_no_longer_defines_its_own_restock():
    cdb = importlib.import_module("empyre.town.ironworks.cannonball_db")
    assert not hasattr(cdb, "restock")
    assert not hasattr(cdb, "restock_item")


def test_cannonball_db_no_longer_defines_the_old_install():
    cdb = importlib.import_module("empyre.town.ironworks.cannonball_db")
    assert not hasattr(cdb, "install_balls")


def test_the_screen_restocks_through_the_shared_module():
    sm = importlib.import_module("empyre.town.ironworks.string_menu")
    src = inspect.getsource(sm)
    assert "bbsengine6.shop" in src or "shared_restock" in src
    assert "restock_item" not in src


def test_the_screen_restock_calls_the_shared_add_for_the_ironworks_shop():
    sm = importlib.import_module("empyre.town.ironworks.string_menu")
    fake = {"success": True, "message": "restocked 5 cannonballs; now 15", "count": 15}
    with patch.object(sm, "inputshopitemname", return_value="cannonballs"), \
         patch.object(sm, "ask_count", return_value=5), \
         patch.object(sm, "_shared_restock_add", return_value=fake) as add, \
         patch.object(sm.io, "echo"):
        sm._restock(MagicMock(), pool=None)
    # The screen asks for the item and the count; the helper fixes the shop to the Iron Works and sets sysop.
    assert add.call_args.args[1] == "cannonballs"
    assert add.call_args.args[2] == 5


def test_the_shared_add_refuses_a_non_sysop():
    cur = MagicMock()
    cur.fetchone.return_value = {"count": 1}
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    assert shared_restock.add(conn, "ironworks", "cannonballs", 5, sysop=False)["success"] is False
