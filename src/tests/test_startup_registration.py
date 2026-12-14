"""The verify, empyre.startup, is a registered runmodule module. The install's registration gate refuses an unregistered
module, so the verify must be registered too, before it runs.
"""

import importlib
from unittest.mock import MagicMock, patch

import pytest

from empyre import install

bbs_module = importlib.import_module("bbsengine6.module")


@pytest.fixture(autouse=True)
def _restore():
    prior = bbs_module.get_require_registration()
    yield
    bbs_module.unregister("empyre.startup")
    for step in install.STEPS:
        bbs_module.unregister(f"empyre.install.{step}")
    bbs_module.set_require_registration(prior)


@pytest.mark.unit
def test_register_also_registers_the_verify_under_startup():
    install.register()
    assert bbs_module.is_module_registered("empyre.startup")


@pytest.mark.unit
def test_the_verify_registration_names_its_callbacks():
    install.register()
    for name in ("init", "access", "buildargs", "main"):
        assert bbs_module.get_module_api("empyre.startup", name) is not None, name


@pytest.mark.unit
def test_the_verify_is_not_an_install_step():
    assert "startup" not in install.STEPS
