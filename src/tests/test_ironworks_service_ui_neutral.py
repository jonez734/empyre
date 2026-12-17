"""The Iron Works domain/service boundary is callable independently of terminal I/O."""

import ast
import inspect

from empyre.town.ironworks import service


def test_service_has_no_terminal_io_imports():
    tree = ast.parse(inspect.getsource(service))
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.append(node.module or "")
    assert not any(module == "bbsengine6.io" or module.startswith("bbsengine6.io.")
                   for module in modules)
    assert "io" not in modules


def test_service_exposes_data_and_transaction_operations_for_any_ui():
    for name in ("catalog", "quote", "inventory", "owner", "bank_account", "buy", "sell", "restock",
                 "set_owner", "clear_owner"):
        assert callable(getattr(service, name, None)), name


def test_quote_rejects_bad_inputs_without_opening_a_database_connection(monkeypatch):
    def should_not_connect(*args, **kwargs):
        raise AssertionError("invalid quote input must not connect")

    monkeypatch.setattr(service.database, "connect", should_not_connect)
    assert service.quote(None, "cannons", "trade") == {
        "success": False, "code": "invalid_direction", "message": "invalid trade direction"
    }
    assert service.quote(None, "cannons", "buy", 0) == {
        "success": False, "code": "invalid_count", "message": "at least one"
    }
    assert service.quote(None, "cannons", "buy", True)["code"] == "invalid_count"
