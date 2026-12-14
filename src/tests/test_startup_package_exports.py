"""empyre.startup is a runmodule module: the package exports the four callbacks, and runmodule(args, "startup") runs
the read-only verify and returns its boolean.

empyre.startup.main is still the verify's module (the checks, CLASSES and REQUIRED), reached by path, not a package
attribute named main that would shadow it.
"""

import importlib
import types
from unittest.mock import MagicMock, patch

import pytest

startup = importlib.import_module("empyre.startup")


@pytest.mark.unit
def test_all_lists_the_four_callbacks():
    assert set(startup.__all__) >= {"init", "main", "access", "buildargs"}


@pytest.mark.unit
@pytest.mark.parametrize("name", ["init", "main", "access", "buildargs"])
def test_each_callback_is_exported_and_callable(name):
    assert callable(getattr(startup, name))


@pytest.mark.unit
def test_the_package_main_is_the_verify_function_not_the_module():
    assert isinstance(startup.main, types.FunctionType)
    assert startup.main.__module__ == "empyre.startup.main"


@pytest.mark.unit
def test_the_module_path_still_reaches_the_verify_module():
    m = importlib.import_module("empyre.startup.main")
    assert isinstance(m, types.ModuleType)
    assert hasattr(m, "_missing_items") and hasattr(m, "CLASSES") and hasattr(m, "REQUIRED")


@pytest.mark.unit
def test_runmodule_startup_returns_the_verify_boolean():
    from empyre import lib as libempyre

    args = MagicMock(debug=False, argv=[], databasename="zoid6test")
    with patch.object(libempyre, "checkmodule", return_value=True), \
         patch("bbsengine6.module.run", return_value=True) as run:
        assert libempyre.runmodule(args, "startup", conn=MagicMock()) is True
    assert run.call_args.args[1] == "empyre.startup"


@pytest.mark.unit
def test_runmodule_startup_returns_false_when_the_verify_fails():
    from empyre import lib as libempyre

    args = MagicMock(debug=False, argv=[], databasename="zoid6test")
    with patch.object(libempyre, "checkmodule", return_value=True), \
         patch("bbsengine6.module.run", return_value=False):
        assert libempyre.runmodule(args, "startup", conn=MagicMock()) is False
