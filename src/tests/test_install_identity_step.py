"""install.identity: empyre's message identity (empyre:message), created on the install's conn before the bank steps.

The news feed sends as this identity and its rate-limit row references it, so it must exist before anything that
sends. It is a runmodule step with the same contract as the other install steps.
"""

import importlib
import inspect
from unittest.mock import MagicMock, patch

import pytest

identity_step = importlib.import_module("empyre.install.identity")


def _args():
    return MagicMock(debug=False, databasename="zoid6test")


@pytest.mark.unit
def test_identity_step_provides_the_four_callbacks_with_the_stub_signatures():
    from bbsengine6.module import check_signature, _stub_init, _stub_access, _stub_buildargs, _stub_main

    for name, stub in (("init", _stub_init), ("access", _stub_access),
                       ("buildargs", _stub_buildargs), ("main", _stub_main)):
        check_signature(getattr(identity_step, name), stub, name=name)


@pytest.mark.unit
def test_identity_step_takes_conn_from_kwargs_and_refuses_without_it():
    assert "conn" not in inspect.signature(identity_step.main).parameters
    with pytest.raises((ValueError, TypeError)):
        identity_step.main(_args())


@pytest.mark.unit
def test_identity_step_creates_empyre_identity_on_the_passed_conn():
    conn = MagicMock()
    with patch.object(identity_step, "ensure_empyre_identity", return_value="empyre:message") as ens:
        assert identity_step.main(_args(), conn=conn) is True
    assert ens.call_args.kwargs.get("conn") is conn


@pytest.mark.unit
def test_identity_step_opens_no_session_of_its_own():
    src = inspect.getsource(identity_step)
    assert "database.connect(" not in src
    assert "getpool(" not in src


@pytest.mark.unit
def test_identity_step_fails_when_the_identity_cannot_be_written():
    conn = MagicMock()
    with patch.object(identity_step, "ensure_empyre_identity", side_effect=RuntimeError("no row")):
        with pytest.raises(RuntimeError):
            identity_step.main(_args(), conn=conn)


@pytest.mark.unit
def test_identity_is_an_install_step_before_the_bank_funding():
    from empyre import install

    assert "identity" in install.STEPS
    assert install.STEPS.index("identity") < install.STEPS.index("fund_app")
