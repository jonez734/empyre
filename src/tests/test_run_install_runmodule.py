"""run_install runs every step through libempyre.runmodule, on one connection, in order.

- the install registers its steps first (install.register);
- each step runs as runmodule(args, "install.<step>", conn=conn), on the single connection the gate checked;
- the run stops at the first step that refuses, and returns 1; a full run returns 0;
- the startup verify runs last, through runmodule, and the install imports no step module directly.
"""

import inspect
from unittest.mock import MagicMock, patch

import pytest

from empyre import __main__ as em
from empyre import install as install_pkg


def _args():
    return MagicMock(debug=False, databasename="zoid6test", argv=[])


def _run(results):
    """Run run_install with the gate and connection faked; runmodule answers from ``results`` by step name."""
    conn = MagicMock()
    calls = []

    def fake_runmodule(args, name, **kwargs):
        calls.append((name, kwargs.get("conn")))
        return results.get(name, True)

    pool_cm = MagicMock()
    pool_cm.__enter__.return_value = conn
    pool_cm.__exit__.return_value = False
    with patch.object(em, "_connect_for_gate", return_value=pool_cm), \
         patch.object(em.checksuperuser, "main", return_value=True), \
         patch.object(em.libempyre, "runmodule", side_effect=fake_runmodule), \
         patch.object(install_pkg, "register") as reg, \
         patch.object(em, "_ensure_bank_and_shop", return_value=True):
        code = em.run_install(_args())
    return code, calls, conn, reg


@pytest.mark.unit
def test_every_step_runs_through_runmodule_in_order():
    code, calls, conn, reg = _run({})
    names = [n for n, _ in calls]
    expected = ["install." + s for s in install_pkg.STEPS] + ["startup"]
    assert names == expected, names
    assert code == 0


@pytest.mark.unit
def test_every_runmodule_call_gets_the_one_connection():
    code, calls, conn, reg = _run({})
    assert calls and all(c is conn for _, c in calls)


@pytest.mark.unit
def test_the_steps_are_registered_before_the_first_runmodule():
    order = []
    conn = MagicMock()
    pool_cm = MagicMock()
    pool_cm.__enter__.return_value = conn
    pool_cm.__exit__.return_value = False

    def fake_runmodule(args, name, **kwargs):
        order.append(("run", name))
        return True

    with patch.object(em, "_connect_for_gate", return_value=pool_cm), \
         patch.object(em.checksuperuser, "main", return_value=True), \
         patch.object(em.libempyre, "runmodule", side_effect=fake_runmodule), \
         patch.object(install_pkg, "register", side_effect=lambda: order.append(("register", None))), \
         patch.object(em, "_ensure_bank_and_shop", return_value=True):
        em.run_install(_args())
    assert order[0] == ("register", None)


@pytest.mark.unit
def test_the_run_stops_at_the_first_refused_step_and_returns_one():
    refused = "install." + install_pkg.STEPS[2]  # counterparties
    code, calls, conn, reg = _run({refused: False})
    names = [n for n, _ in calls]
    assert names[-1] == refused
    later = [s for s in install_pkg.STEPS[3:]]
    assert not any(("install." + s) in names for s in later)
    assert code == 1


@pytest.mark.unit
def test_a_refused_gate_runs_no_step():
    conn = MagicMock()
    pool_cm = MagicMock()
    pool_cm.__enter__.return_value = conn
    pool_cm.__exit__.return_value = False
    with patch.object(em, "_connect_for_gate", return_value=pool_cm), \
         patch.object(em.checksuperuser, "main", return_value=False), \
         patch.object(em.libempyre, "runmodule") as rm:
        assert em.run_install(_args()) == 1
    rm.assert_not_called()


@pytest.mark.unit
def test_install_imports_no_step_module_directly():
    src = inspect.getsource(em.run_install)
    for forbidden in ("from empyre.market", "from .market", "bank_install.", "shop_float.", "identity.",
                      "startup_main.", "from .startup import main", "from .startup import checkempyre"):
        assert forbidden not in src, forbidden


@pytest.mark.unit
def test_the_verify_entry_points_run_the_startup_module_through_runmodule():
    for fn in (em.run_startup_check, em.main_exit_code):
        src = inspect.getsource(fn)
        assert 'runmodule(args, "startup"' in src, fn.__name__
        assert "startup.main" not in src and "startup_main" not in src, fn.__name__
