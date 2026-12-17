"""Iron Works service restocking delegates to shared bbsengine6 Shop stock."""

import importlib
from pathlib import Path
from unittest.mock import MagicMock, patch

from bbsengine6.shop import restock as shared_restock

service = importlib.import_module("empyre.town.ironworks.service")
main = importlib.import_module("empyre.town.ironworks.main")


def test_ironworks_service_restock_delegates_to_shared_shop_stock():
    args = object()
    conn = MagicMock()
    result = {"success": True, "message": "restocked 5 cannonballs; now 15", "count": 15}
    with patch.object(service.database, "connect") as connect, \
            patch.object(shared_restock, "add", return_value=result) as add:
        connect.return_value.__enter__.return_value = conn
        assert service.restock(args, "cannonballs", 5, sysop=True) == result
    add.assert_called_once_with(conn, service.SHOP, "cannonballs", 5, sysop=True, args=args)
    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()


def test_a_failed_shared_restock_rolls_back():
    conn = MagicMock()
    result = {"success": False, "message": "only a sysop may restock"}
    with patch.object(service.database, "connect") as connect, \
            patch.object(shared_restock, "add", return_value=result):
        connect.return_value.__enter__.return_value = conn
        assert service.restock(object(), "cannonballs", 5, sysop=False) == result
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()


def test_terminal_menu_routes_admin_work_through_shop_office():
    assert "shop.office" in main.OFFICE_MODULE
    assert "run_office" in main._shop_loop.__code__.co_names


def test_legacy_ironworks_modules_are_removed():
    root = Path(main.__file__).parent
    for name in ("cannonball_db.py", "info.py", "lib.py", "prompt.py", "string_menu.py"):
        assert not (root / name).exists(), name
