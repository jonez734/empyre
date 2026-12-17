"""empyre --install funds empyre_bank from zoid6_bank. allocate() only moves money between existing accounts, so the
install must create empyre_bank first (Account.get_or_create, zero balance), then fund it.

The service is a real BankService in the guard test, so a wrong call path (get_or_create on the service rather than
its account) fails here rather than at the live install.
"""

import importlib
from unittest.mock import MagicMock, patch

bank_install = importlib.import_module("empyre.bank_install")


def test_the_app_account_is_created_before_it_is_funded():
    svc = MagicMock()
    svc.get_balance.return_value = 10_000_000
    order = []
    svc.account.get_or_create.side_effect = lambda *a, **k: order.append("create") or {"moniker": "empyre_bank"}
    svc.install_app_account.side_effect = lambda *a, **k: order.append("fund") or {"success": True}
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        result = bank_install.fund_app(MagicMock(), "empyre", allocation={"pool": 1, "apps": {"empyre": 100_000}})
    svc.account.get_or_create.assert_called_once_with("empyre_bank", 0)
    assert order == ["create", "fund"]
    assert result["success"] is True


def test_no_pool_refuses_before_creating_anything():
    svc = MagicMock()
    svc.get_balance.return_value = 0
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        result = bank_install.fund_app(MagicMock(), "empyre", allocation={"pool": 1, "apps": {"empyre": 1}})
    assert result["success"] is False
    svc.account.get_or_create.assert_not_called()
    svc.install_app_account.assert_not_called()


def test_the_account_call_path_exists_on_the_real_service():
    """Guard: get_or_create is on BankService.account. A MagicMock cannot show this, so check the real class."""
    from bbsengine6.bank import bank as bank_mod

    assert not hasattr(bank_mod.BankService, "get_or_create")
    assert hasattr(bank_mod.Account, "get_or_create")


def test_the_iron_works_account_is_created_at_install_with_no_pool_funding():
    """The Building/Shop install helper creates the coins account; no pool seed or issue funds Iron Works."""
    conn = MagicMock()
    with patch("bbsengine6.database.connect") as connect, \
            patch("empyre.install.helpers.ensure_town_shop") as ensure_shop, \
            patch("empyre.install.helpers.ensure_items") as ensure_items:
        connect.return_value.__enter__.return_value = conn
        result = bank_install.create_iron_works(MagicMock())
    assert result["success"] is True
    ensure_shop.assert_called_once()
    assert ensure_shop.call_args.kwargs["kind"] == "ironworks"
    assert ensure_shop.call_args.kwargs["building_location"] == "town"
    ensure_items.assert_called_once()


def test_the_install_creates_the_iron_works_stock_from_config(tmp_path, monkeypatch):
    """The stock rows are created at install with the configured starting counts; a rerun changes nothing."""
    import json as _json
    from unittest.mock import MagicMock as _MM, patch as _patch

    cfgfile = tmp_path / "zoid6.json"
    cfgfile.write_text(_json.dumps({"ironworks": {"items": {
        "cannons": {"price": 50, "stock": 12},
        "cannonballs": {"price": 2, "stock": 300},
    }}}), encoding="utf-8")
    conn = _MM()
    args = _MM()
    with _patch("empyre.install.helpers.ensure_town_shop") as ensure_shop, \
            _patch("empyre.install.helpers.ensure_items") as ensure_items:
        bank_install.create_iron_works(args, conn=conn, config=str(cfgfile))
    ensure_shop.assert_called_once_with(args, "ironworks", "town", "ironworks_bank", "ironworks.main",
                                        kind="ironworks", building_location="town", conn=conn)
    items = ensure_items.call_args.args
    assert items[1:] == (conn, "ironworks", {
        "cannons": {"price": 50, "buyprice": 25, "stock": 12},
        "cannonballs": {"price": 2, "buyprice": 1, "stock": 300},
    })
