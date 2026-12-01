"""bank_transact() runs a bank call and reports whether it went through.

Every caller that changes coins must check the result before it changes anything else. This helper is that check,
in one place, so the callers cannot each forget it.
"""

import importlib
from unittest.mock import MagicMock, patch

lib = importlib.import_module("empyre.lib")


def test_a_successful_call_returns_true():
    with patch.object(lib.io, "echo") as echo:
        ok = lib.bank_transact(lambda: {"success": True})
    assert ok is True
    echo.assert_not_called()


def test_a_refused_call_returns_false_and_shows_the_message():
    with patch.object(lib.io, "echo") as echo:
        ok = lib.bank_transact(lambda: {"success": False, "message": "insufficient funds"})
    assert ok is False
    assert any("insufficient funds" in str(c.args[0]) for c in echo.call_args_list)


def test_an_exception_returns_false_and_shows_it():
    def boom():
        raise RuntimeError("bank is down")

    with patch.object(lib.io, "echo") as echo:
        ok = lib.bank_transact(boom)
    assert ok is False
    assert any("bank is down" in str(c.args[0]) for c in echo.call_args_list)
