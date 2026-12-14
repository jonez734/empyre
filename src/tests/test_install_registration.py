"""The install's step modules are registered before runmodule runs them, from a fixed list in code.

- install.STEPS is the fixed list of step names; each names a real module in empyre.install.
- install.register() registers every step with bbsengine6 and turns require_registration on.
- An unregistered install step is refused by runmodule (the registry gate), so a mis-named or injected name cannot run.
"""

import importlib
from unittest.mock import MagicMock, patch

import pytest

install = importlib.import_module("empyre.install")
bbs_module = importlib.import_module("bbsengine6.module")


@pytest.fixture(autouse=True)
def _restore_registry():
    prior = bbs_module.get_require_registration()
    yield
    for name in install.STEPS:
        bbs_module.unregister(f"empyre.install.{name}")
    bbs_module.set_require_registration(prior)


@pytest.mark.unit
def test_steps_is_a_fixed_tuple_of_the_install_modules():
    assert isinstance(install.STEPS, tuple)
    assert install.STEPS == (
        "schema", "startup", "precheck", "identity", "fund_app", "counterparties", "currency", "iron_works", "market", "sawmill",
        "shop_float",
    )


@pytest.mark.unit
@pytest.mark.parametrize("step", install.STEPS)
def test_every_step_names_a_real_module_with_the_four_callbacks(step):
    m = importlib.import_module(f"empyre.install.{step}")
    for name in ("init", "access", "buildargs", "main"):
        assert callable(getattr(m, name, None)), f"{step}.{name}"


@pytest.mark.unit
def test_register_registers_every_step_and_turns_the_gate_on():
    install.register()
    for step in install.STEPS:
        assert bbs_module.is_module_registered(f"empyre.install.{step}"), step
    assert bbs_module.get_require_registration() is True


@pytest.mark.unit
def test_register_is_idempotent():
    install.register()
    install.register()
    for step in install.STEPS:
        assert bbs_module.is_module_registered(f"empyre.install.{step}")


@pytest.mark.unit
def test_an_unregistered_install_step_is_refused_by_runmodule():
    from empyre import lib as libempyre

    bbs_module.set_require_registration(True)
    bbs_module.unregister("empyre.install.precheck")
    args = MagicMock(debug=False, argv=[], databasename="zoid6test")
    with patch.object(bbs_module, "run") as run:
        result = libempyre.runmodule(args, "install.precheck", conn=MagicMock())
    assert result is False
    run.assert_not_called()


@pytest.mark.unit
def test_a_name_outside_the_fixed_list_is_not_an_install_step():
    assert "../../etc" not in install.STEPS
    assert all(s.isidentifier() for s in install.STEPS)
