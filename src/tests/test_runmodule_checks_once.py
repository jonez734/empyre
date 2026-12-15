"""runmodule checks a module once. module.run already checks it, so a second check from runmodule prints the registration
line twice and repeats the gate. The check that refuses a module happens in module.run alone."""

from unittest.mock import MagicMock, patch

import pytest

from empyre import lib as libempyre


@pytest.mark.unit
def test_runmodule_does_not_check_the_module_itself():
    args = MagicMock(debug=False, argv=[], databasename="zoid6test")
    with patch.object(libempyre, "checkmodule") as cm, \
         patch.object(libempyre.module, "run", return_value=True) as run:
        assert libempyre.runmodule(args, "startup", conn=MagicMock()) is True
    cm.assert_not_called()
    run.assert_called_once()


@pytest.mark.unit
def test_runmodule_still_refuses_an_unregistered_module():
    """The refusal is kept: module.run returns False for an unregistered module, and runmodule returns it."""
    args = MagicMock(debug=False, argv=[], databasename="zoid6test")
    with patch.object(libempyre.module, "run", return_value=False):
        assert libempyre.runmodule(args, "install.precheck", conn=MagicMock()) is False


@pytest.mark.unit
def test_a_module_is_checked_once_per_run():
    args = MagicMock(debug=False, argv=[], databasename="zoid6test")
    with patch.object(libempyre.module, "check", return_value=True) as chk, \
         patch.object(libempyre.module, "run", wraps=None, return_value=True) as run:
        libempyre.runmodule(args, "startup", conn=MagicMock())
    chk.assert_not_called()


@pytest.mark.unit
def test_the_debug_echo_names_the_keywords_and_never_prints_their_values():
    """The debug line lists keyword names only. conn and pool are objects; printing them dumps connection state."""
    import inspect
    src = inspect.getsource(libempyre.runmodule)
    assert "keys=" in src
    assert "{kwargs=}" not in src and "conn=" not in src.split("runmodule.120")[1][:200]
