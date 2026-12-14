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
    """The install runs every step through runmodule. This fixture answers runmodule and records each call."""
    calls = []

    def answer(args, name, **kwargs):
        calls.append(name)
        return True

    with patch("empyre.lib.runmodule", side_effect=answer) as rm, \
            patch("empyre.install.register"):
        yield {"calls": calls, "runmodule": rm}


def test_a_non_superuser_is_refused_before_any_install_step(steps):
    args = _args("--install", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.__main__.checksuperuser.main", return_value=False):
        rc = em.run_install(args)
    assert rc == 1
    assert steps["calls"] == [], "a refused gate runs no step"


def test_a_superuser_passes_the_gate_and_runs_the_steps(steps):
    args = _args("--install", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.__main__.checksuperuser.main", return_value=True), \
            patch("empyre.__main__._ensure_bank_and_shop", return_value=True):
        rc = em.run_install(args)
    assert rc == 0
    from empyre import install as install_pkg
    assert steps["calls"] == ["install." + s for s in install_pkg.STEPS] + ["startup.main"]


def test_install_fails_when_empyre_bank_cannot_be_funded(steps):
    args = _args("--install", "--databasename=zoid6test")

    def refuse_fund(args, name, **kwargs):
        steps["calls"].append(name)
        return name != "install.fund_app"

    steps["runmodule"].side_effect = refuse_fund
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.__main__.checksuperuser.main", return_value=True), \
            patch("empyre.__main__._ensure_bank_and_shop", return_value=True):
        rc = em.run_install(args)
    assert rc == 1
    assert steps["calls"][-1] == "install.fund_app"


def _verify_answers(result):
    """runmodule answers the verify (startup.main) with ``result``; any other step passes."""
    def answer(args, name, **kwargs):
        return result if name == "startup.main" else True
    return answer


def test_startup_flag_runs_verify_and_returns_its_result():
    args = _args("--startup", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.lib.runmodule", side_effect=_verify_answers(False)) as rm:
        assert em.run_startup_check(args) == 1
    assert rm.call_args.args[1] == "startup.main"


def test_startup_flag_returns_zero_when_verify_passes():
    args = _args("--startup", "--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.lib.runmodule", side_effect=_verify_answers(True)):
        assert em.run_startup_check(args) == 0


def test_a_normal_run_aborts_with_a_nonzero_exit_when_verify_fails():
    args = _args("--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.lib.runmodule", side_effect=_verify_answers(False)), \
            patch("empyre.__main__.run_game") as game:
        assert em.main_exit_code(args) == 1
    game.assert_not_called()


def test_a_normal_run_starts_the_game_when_verify_passes():
    args = _args("--databasename=zoid6test")
    with patch("empyre.__main__._connect_for_gate", return_value=MagicMock()), \
            patch("empyre.lib.runmodule", side_effect=_verify_answers(True)), \
            patch("empyre.__main__.run_game", return_value=0) as game:
        assert em.main_exit_code(args) == 0
    game.assert_called_once()

def test_every_install_step_gets_the_same_open_connection():
    """Regression: run_install passed no connection to the steps, so checkempyre read conn=None and crashed.

    One connection serves the whole install, and every step, the verify included, receives it through runmodule.
    """
    conn = MagicMock(name="conn")
    args = _args("--install", "--databasename=zoid6")
    seen = []

    def record(a, name, **kw):
        seen.append((name, kw.get("conn")))
        return True

    with patch("empyre.__main__._connect_for_gate") as gate_conn, \
            patch("empyre.__main__._ensure_bank_and_shop", return_value=True), \
            patch("empyre.__main__.checksuperuser.main", return_value=True), \
            patch("empyre.lib.runmodule", side_effect=record), \
            patch("empyre.install.register"):
        gate_conn.return_value.__enter__.return_value = conn
        rc = em.run_install(args)
    assert rc == 0
    assert seen and all(c is conn for _, c in seen), seen
