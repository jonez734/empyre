"""``empyre --install``: the superuser gate runs first and refuses before any DDL.

Written before the split. The gate is bbsengine6's checksuperuser.main (the role the connection runs as must have
rolsuper). A refusal must run none of the install steps: the owner gate, the imports, and the grants stay uncalled.
"""

import argparse
from unittest.mock import MagicMock, patch

import pytest

from empyre import __main__ as em
from empyre import lib as libempyre


def _args(*argv):
    return libempyre.buildargs().parse_args(list(argv))


def test_install_flag_defaults_false():
    assert _args().install is False


def test_install_flag_sets_true():
    args = _args("--install", "--databasename=zoid6test")
    assert args.install is True
    assert args.databasename == "zoid6test"


def test_startup_flag_defaults_false_and_sets_true():
    assert _args().startup is False
    assert _args("--startup").startup is True


@pytest.fixture
def steps():
    """Every install step, mocked. A refused install must call none of them."""
    with patch("empyre.startup.checkempyre.main", return_value=True) as owner, \
            patch("empyre.startup.main.install_objects", return_value=True) as imports, \
            patch("empyre.startup.main.verify", return_value=True) as verify:
        yield {"owner": owner, "imports": imports, "verify": verify}


def test_a_non_superuser_is_refused_before_any_install_step(steps):
    args = _args("--install", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.__main__.checksuperuser.main", return_value=False):
        rc = em.run_install(args)
    assert rc == 1
    steps["owner"].assert_not_called()
    steps["imports"].assert_not_called()
    steps["verify"].assert_not_called()


def test_a_superuser_passes_the_gate_and_runs_the_steps(steps):
    args = _args("--install", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.__main__.checksuperuser.main", return_value=True), \
            patch("empyre.bank_install.fund_app", return_value={"success": True}), \
            patch("empyre.bank_install.create_sawmill", return_value={"success": True}), \
            patch("empyre.__main__._ensure_bank_and_shop", return_value=True), \
            patch("empyre.__main__._require_zoid6_pool", return_value=True), \
            patch("empyre.shop_float.create_shop_float", return_value={"success": True}), \
            patch("empyre.__main__._ensure_bank_and_shop", return_value=True), \
            patch("empyre.__main__._require_zoid6_pool", return_value=True):
        rc = em.run_install(args)
    assert rc == 0
    steps["owner"].assert_called_once()
    steps["imports"].assert_called_once()
    steps["verify"].assert_called_once()


def test_install_fails_when_empyre_bank_cannot_be_funded(steps):
    args = _args("--install", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.__main__.checksuperuser.main", return_value=True), \
            patch("empyre.bank_install.fund_app", return_value={"success": False, "message": "zoid6 --install has not run"}):
        rc = em.run_install(args)
    assert rc == 1


def test_startup_flag_runs_verify_and_returns_its_result():
    args = _args("--startup", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.startup.main.verify", return_value=False) as verify:
        assert em.run_startup_check(args) == 1
    verify.assert_called_once()


def test_startup_flag_returns_zero_when_verify_passes():
    args = _args("--startup", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.startup.main.verify", return_value=True):
        assert em.run_startup_check(args) == 0


def test_a_normal_run_aborts_with_a_nonzero_exit_when_verify_fails():
    args = _args("--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.startup.main.verify", return_value=False), \
            patch("empyre.__main__.run_game") as game:
        assert em.main_exit_code(args) == 1
    game.assert_not_called()


def test_a_normal_run_starts_the_game_when_verify_passes():
    args = _args("--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.startup.main.verify", return_value=True), \
            patch("empyre.__main__.run_game", return_value=0) as game:
        assert em.main_exit_code(args) == 0
    game.assert_called_once()


def test_every_install_step_gets_the_same_open_connection():
    """Regression: run_install passed no connection to the steps, so checkempyre read conn=None and crashed.

    One connection serves the whole install, and every step receives it. It must be open when each step runs.
    """
    conn = MagicMock(name="conn")
    args = _args("--install", "--databasename=zoid6")
    seen = {}

    def record(name):
        def _step(a, **kw):
            seen[name] = kw.get("conn")
            return True
        return _step

    with patch("empyre.__main__._connect_for_gate") as gate_conn, \
            patch("empyre.bank_install.fund_app", return_value={"success": True}), \
            patch("empyre.bank_install.create_sawmill", return_value={"success": True}), \
            patch("empyre.__main__._ensure_bank_and_shop", return_value=True), \
            patch("empyre.__main__._require_zoid6_pool", return_value=True), \
            patch("empyre.bank_install.create_counterparty_accounts", return_value={"success": True}), \
            patch("empyre.bank_install.set_empyre_currency", return_value={"success": True}), \
            patch("empyre.bank_install.create_iron_works", return_value={"success": True}), \
            patch("empyre.market.seed.create_market", return_value={"success": True}), \
            patch("empyre.shop_float.create_shop_float", return_value={"success": True}), \
            patch("empyre.__main__.checksuperuser.main", return_value=True), \
            patch("empyre.startup.checkempyre.main", side_effect=record("owner")), \
            patch("empyre.startup.main.install_objects", side_effect=record("install")), \
            patch("empyre.startup.main.verify", side_effect=record("verify")):
        gate_conn.return_value.__enter__.return_value = conn
        rc = em.run_install(args)
    assert rc == 0
    assert seen == {"owner": conn, "install": conn, "verify": conn}
