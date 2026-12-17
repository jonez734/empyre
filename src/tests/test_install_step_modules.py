"""The empyre install step modules: each one is a runmodule module with the same contract.

Shared rules, checked for every step:
- it provides init, access, buildargs and main with the signatures bbsengine6's module check expects;
- main reads conn from kwargs and uses only that session (no second connection is opened);
- main returns True on success and False on failure;
- access allows the step only when the install is running (it refuses an ordinary command).
"""

import importlib
import inspect
from unittest.mock import MagicMock, patch

import pytest

STEPS = (
    "precheck",
    "fund_app",
    "counterparties",
    "currency",
    "ironworks",
    "market",
    "sawmill",
    "shop_float",
)


def _mod(name):
    return importlib.import_module(f"empyre.install.{name}")


def _args():
    return MagicMock(debug=False, databasename="zoid6test")


# ---- the module contract ------------------------------------------------

@pytest.mark.unit
@pytest.mark.parametrize("step", STEPS)
def test_each_step_provides_the_four_callbacks(step):
    m = _mod(step)
    for name in ("init", "access", "buildargs", "main"):
        assert callable(getattr(m, name, None)), f"{step}.{name} must be callable"


@pytest.mark.unit
@pytest.mark.parametrize("step", STEPS)
def test_each_callback_matches_the_bbsengine6_stub_signature(step):
    from bbsengine6.module import check_signature, _stub_init, _stub_access, _stub_buildargs, _stub_main

    m = _mod(step)
    for name, stub in (("init", _stub_init), ("access", _stub_access),
                       ("buildargs", _stub_buildargs), ("main", _stub_main)):
        check_signature(getattr(m, name), stub, name=name)


@pytest.mark.unit
@pytest.mark.parametrize("step", STEPS)
def test_main_takes_conn_from_kwargs_not_a_parameter(step):
    sig = inspect.signature(_mod(step).main)
    assert "conn" not in sig.parameters
    assert any(p.kind is inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())


@pytest.mark.unit
@pytest.mark.parametrize("step", STEPS)
def test_access_allows_only_the_install_operation(step):
    m = _mod(step)
    assert m.access(_args(), "run") is True
    assert m.access(_args(), "list") is not True


@pytest.mark.unit
@pytest.mark.parametrize("step", STEPS)
def test_main_refuses_a_missing_conn(step):
    with pytest.raises((ValueError, TypeError)):
        _mod(step).main(_args())


@pytest.mark.unit
@pytest.mark.parametrize("step", STEPS)
def test_a_step_opens_no_session_of_its_own(step):
    """Each step runs on the install's conn; nothing it calls may open a second connection."""
    src = inspect.getsource(_mod(step))
    assert "database.connect(" not in src
    assert "getpool(" not in src


# ---- precheck ------------------------------------------------------------

@pytest.mark.unit
def test_precheck_refuses_when_zoid6_has_no_pool():
    m = _mod("precheck")
    with patch.object(m, "Account") as acct:
        acct.return_value.get.return_value = {"balance": 0}
        assert m.main(_args(), conn=MagicMock()) is False


@pytest.mark.unit
def test_precheck_passes_when_zoid6_has_a_pool_and_reads_on_the_passed_conn():
    m = _mod("precheck")
    conn = MagicMock()
    with patch.object(m, "Account") as acct:
        acct.return_value.get.return_value = {"balance": 9_000_000}
        assert m.main(_args(), conn=conn) is True
    assert acct.return_value.get.call_args.kwargs.get("conn") is conn


# ---- fund_app ------------------------------------------------------------

@pytest.mark.unit
def test_fund_app_creates_the_app_account_in_coins_on_the_passed_conn():
    m = _mod("fund_app")
    conn = MagicMock()
    with patch.object(m, "Account") as acct, \
         patch("empyre.install.fund_app.bankmod.BankService") as svc, \
         patch.object(m, "amount_for", return_value=100_000):
        svc.return_value.install_app_account.return_value = {"success": True}
        assert m.main(_args(), conn=conn) is True
    call = acct.return_value.ensure.call_args
    assert call.args[0] == "empyre_bank"
    assert call.kwargs.get("currency") == "coins"
    assert call.kwargs.get("conn") is conn


@pytest.mark.unit
def test_fund_app_funds_on_the_passed_conn_and_fails_on_a_refused_transfer():
    m = _mod("fund_app")
    conn = MagicMock()
    with patch.object(m, "Account"), \
         patch("empyre.install.fund_app.bankmod.BankService") as svc, \
         patch.object(m, "amount_for", return_value=100_000):
        svc.return_value.install_app_account.return_value = {"success": False, "message": "no funds"}
        assert m.main(_args(), conn=conn) is False
    assert svc.return_value.install_app_account.call_args.kwargs.get("conn") is conn


# ---- counterparties ---------------------------------------------------

@pytest.mark.unit
def test_counterparties_creates_barbarians_and_ironworks_in_coins_on_the_passed_conn():
    m = _mod("counterparties")
    conn = MagicMock()
    with patch.object(m, "Account") as acct, \
         patch.object(m, "counterparty_names", return_value=("barbarians_bank", "ironworks_bank")):
        assert m.main(_args(), conn=conn) is True
    names = [c.args[0] for c in acct.return_value.ensure.call_args_list]
    assert names == ["barbarians_bank", "ironworks_bank"]
    assert all(c.kwargs.get("currency") == "coins" for c in acct.return_value.ensure.call_args_list)
    assert all(c.kwargs.get("conn") is conn for c in acct.return_value.ensure.call_args_list)


# ---- currency ---------------------------------------------------------

@pytest.mark.unit
def test_currency_sets_the_empyre_accounts_to_coins_on_the_passed_conn():
    m = _mod("currency")
    conn = MagicMock()
    with patch.object(m, "set_empyre_currency", return_value={"success": True}) as sec:
        assert m.main(_args(), conn=conn) is True
    assert sec.call_args.args[0] is conn


@pytest.mark.unit
def test_currency_fails_when_the_update_is_refused():
    m = _mod("currency")
    with patch.object(m, "set_empyre_currency", return_value={"success": False}):
        assert m.main(_args(), conn=MagicMock()) is False


# ---- ironworks and market ---------------------------------------------

@pytest.mark.unit
def test_ironworks_creates_its_town_shop_and_items_on_the_passed_conn():
    m = _mod("ironworks")
    conn = MagicMock()
    with patch.object(m, "ensure_town_shop") as ets, patch.object(m, "ensure_items") as ei, \
         patch.object(m, "items_for_shop", return_value={"cannons": {"price": 50, "buyprice": 25, "stock": 3}}):
        assert m.main(_args(), conn=conn) is True
    ets.assert_called_once()
    assert ets.call_args.args[1] == "ironworks"
    assert ets.call_args.kwargs.get("conn") is conn
    assert ei.call_args.args[1] is conn and ei.call_args.args[2] == "ironworks"


@pytest.mark.unit
def test_market_creates_its_town_shop_on_barbarians_bank_and_its_items():
    m = _mod("market")
    conn = MagicMock()
    with patch.object(m, "ensure_town_shop") as ets, patch.object(m, "ensure_items") as ei, \
         patch.object(m, "items_for_shop", return_value={"grain": {"price": 4, "buyprice": 2, "stock": 10}}):
        assert m.main(_args(), conn=conn) is True
    assert ets.call_args.args[1] == "market"
    assert ets.call_args.args[3] == "barbarians_bank"
    assert ei.call_args.args[2] == "market"


@pytest.mark.unit
def test_market_does_not_create_a_market_bank_account():
    src = inspect.getsource(_mod("market"))
    assert "market_bank" not in src


# ---- sawmill ----------------------------------------------------------

@pytest.mark.unit
def test_sawmill_runs_its_seed_on_the_passed_conn():
    m = _mod("sawmill")
    conn = MagicMock()
    with patch.object(m, "create_sawmill", return_value={"success": True}) as cs:
        assert m.main(_args(), conn=conn) is True
    assert cs.call_args.kwargs.get("conn") is conn


@pytest.mark.unit
def test_sawmill_fails_when_the_seed_is_refused():
    m = _mod("sawmill")
    with patch.object(m, "create_sawmill", return_value={"success": False, "message": "pool too short"}):
        assert m.main(_args(), conn=MagicMock()) is False


# ---- shop_float -------------------------------------------------------

@pytest.mark.unit
def test_shop_float_seeds_each_shop_on_the_passed_conn():
    m = _mod("shop_float")
    conn = MagicMock()
    with patch.object(m, "create_shop_float", return_value={"success": True}) as csf:
        assert m.main(_args(), conn=conn) is True
    shops = [c.args[1] for c in csf.call_args_list]
    assert shops == ["ironworks", "market"]
    assert all(c.kwargs.get("conn") is conn for c in csf.call_args_list)


@pytest.mark.unit
def test_shop_float_stops_at_the_first_failed_shop():
    m = _mod("shop_float")
    results = [{"success": False, "message": "no funds"}, {"success": True}]
    with patch.object(m, "create_shop_float", side_effect=results) as csf:
        assert m.main(_args(), conn=MagicMock()) is False
    assert csf.call_count == 1


@pytest.mark.unit
def test_counterparties_reads_the_iron_works_counterparty_from_the_config_file(tmp_path):
    """The Iron Works counterparty comes from ironworks.counterparty in zoid6.json, read as a file, not a dict."""
    import json

    m = _mod("counterparties")
    cfg = tmp_path / "zoid6.json"
    cfg.write_text(json.dumps({"ironworks": {"counterparty": "shopbank_x"}}), encoding="utf-8")
    assert m.counterparty_names(str(cfg)) == ("barbarians_bank", "shopbank_x")


@pytest.mark.unit
def test_counterparties_create_both_configured_shop_accounts(tmp_path):
    import json

    m = _mod("counterparties")
    cfg = tmp_path / "zoid6.json"
    cfg.write_text(json.dumps({
        "trade": {"counterparty": "market_bank_x"},
        "ironworks": {"counterparty": "ironworks_bank_x"},
    }), encoding="utf-8")
    assert m.counterparty_names(str(cfg)) == ("barbarians_bank", "market_bank_x", "ironworks_bank_x")


@pytest.mark.unit
def test_create_sawmill_does_not_commit_or_roll_back_a_passed_conn():
    """On the install's conn the sawmill is one step of one transaction: it must leave commit and rollback to the
    install, so a later failure undoes the earlier steps together."""
    from empyre import bank_install

    conn = MagicMock()
    cur = MagicMock()
    cur.fetchone.return_value = {"building_exists": False, "account_exists": False, "seed_record_exists": False}
    conn.cursor.return_value.__enter__.return_value = cur
    with patch("empyre.bank_install.bank.BankService") as svc, \
         patch("empyre.building.Account.ensure"), \
         patch("empyre.building.ensure", return_value={"moniker": "sawmill_mainland_1"}), \
         patch("empyre.buildings.building_seed_credits", return_value=5000), \
         patch("empyre.buildings.credit_to_coin_rate", return_value=2):
        svc.return_value.remove_funds.return_value = {"success": False, "message": "pool too short"}
        result = bank_install.create_sawmill(_args(), conn=conn)
    assert result["success"] is False
    conn.rollback.assert_not_called()
    conn.commit.assert_not_called()


@pytest.mark.unit
def test_create_sawmill_success_on_a_passed_conn_leaves_the_commit_to_the_caller():
    from empyre import bank_install

    conn = MagicMock()
    cur = MagicMock()
    cur.fetchone.return_value = {"building_exists": False, "account_exists": False, "seed_record_exists": False}
    conn.cursor.return_value.__enter__.return_value = cur
    with patch("empyre.bank_install.bank.BankService") as svc, \
         patch("empyre.building.Account.ensure"), \
         patch("empyre.building.ensure", return_value={"moniker": "sawmill_mainland_1"}), \
         patch("empyre.buildings.building_seed_credits", return_value=5000), \
         patch("empyre.buildings.credit_to_coin_rate", return_value=2):
        svc.return_value.remove_funds.return_value = {"success": True}
        svc.return_value.add_funds.return_value = {"success": True}
        result = bank_install.create_sawmill(_args(), conn=conn)
    assert result["success"] is True
    conn.commit.assert_not_called()


@pytest.mark.unit
def test_shop_float_does_not_commit_or_roll_back_a_passed_conn():
    """The float is one step of the install's transaction, so it leaves commit and rollback to the install."""
    from empyre import shop_float

    conn = MagicMock()
    cur = MagicMock()
    cur.fetchone.side_effect = [
        {"moniker": "ironworks"},
        {"moniker": "ironworks", "kind": "ironworks", "location": "town",
         "bankaccount": "ironworks_bank", "ownermoniker": None},
        {"moniker": "ironworks", "bankaccount": "ironworks_bank", "ownermoniker": None},
        {"moniker": "ironworks"},
        None,
    ]
    conn.cursor.return_value.__enter__.return_value = cur
    with patch("empyre.shop_float.bank.BankService") as svc, \
         patch("empyre.shop_float.building.shop_consistency_error", return_value=None), \
         patch("empyre.shop_float.building.bank_account", return_value="ironworks_bank"):
        svc.return_value.remove_funds.return_value = {"success": True}
        svc.return_value.add_funds.return_value = {"success": True}
        result = shop_float.create_shop_float(_args(), "ironworks", conn=conn)
    assert result["success"] is True
    conn.commit.assert_not_called()
    conn.rollback.assert_not_called()


@pytest.mark.unit
def test_shop_float_refusal_on_a_passed_conn_is_not_rolled_back_here():
    from empyre import shop_float

    conn = MagicMock()
    cur = MagicMock()
    cur.fetchone.side_effect = [{"bankaccount": "ironworks_bank"}, None]
    conn.cursor.return_value.__enter__.return_value = cur
    with patch("empyre.shop_float.bank.BankService") as svc:
        svc.return_value.remove_funds.return_value = {"success": False, "message": "pool short"}
        result = shop_float.create_shop_float(_args(), "ironworks", conn=conn)
    assert result["success"] is False
    conn.rollback.assert_not_called()
