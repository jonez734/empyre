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
    """The Iron Works earns its coins from sales; the install creates its account at zero and does not fund it."""
    svc = MagicMock()
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        bank_install.create_iron_works(MagicMock())
    svc.account.get_or_create.assert_called_once_with("ironworks_bank", 0)
    svc.install_app_account.assert_not_called()
    svc.issue.assert_not_called()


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
    cur = _MM()
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchone.return_value = None
    with _patch.object(bank_install.bank, "BankService", return_value=_MM()):
        bank_install.create_iron_works(_MM(), conn=conn, config=str(cfgfile))
    # Stock lives in the shop storage: (shop, item, count) per row.
    inserted = {c.args[1][1]: c.args[1][2] for c in cur.execute.call_args_list if "insert into empyre.__shop_storage" in c.args[0]}
    assert inserted == {"cannons": 12, "cannonballs": 300}
