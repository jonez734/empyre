"""After successful authentication, Empyre invokes bbsengine6's generic legacy-credit migration on the session connection.
A migration refusal rolls back and is logged, but does not block login; credits stay for retry next session.
"""

from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from empyre import session


def _args():
    return MagicMock(debug=False, databasename="zoid6test")


def _connection():
    conn = MagicMock()
    @contextmanager
    def connect(*args, **kwargs):
        yield conn
    return conn, connect


@pytest.mark.unit
def test_authenticated_member_migration_runs_after_auth_on_one_conn():
    conn, connect = _connection()
    order = []
    with patch.object(session.auth, "authenticate", side_effect=lambda args: order.append("auth") or "alice"), \
         patch.object(session.database, "connect", side_effect=lambda *a, **k: (order.append("connect") or connect(*a, **k))), \
         patch.object(session, "migrate_legacy_credits", side_effect=lambda *a, **k: order.append("migrate") or
                      {"success": True, "migrated": True}) as migration, \
         patch.object(session.bank, "get_starting_balance", return_value=1000):
        assert session.open_session(_args(), MagicMock()) == "alice"
    assert order.index("auth") < order.index("migrate")
    call = migration.call_args
    assert call.args[1] == "alice"
    assert call.kwargs["pool_account"] == "zoid6_bank"
    assert call.kwargs["initial_amount"] == 1000
    assert call.kwargs["conn"] is conn
    conn.commit.assert_called_once()


@pytest.mark.unit
def test_auth_refusal_does_not_run_migration():
    with patch.object(session.auth, "authenticate", return_value=None), \
         patch.object(session, "migrate_legacy_credits") as migrate:
        assert session.open_session(_args(), MagicMock()) is None
    migrate.assert_not_called()


@pytest.mark.unit
def test_migration_refusal_rolls_back_but_does_not_block_login():
    conn, connect = _connection()
    with patch.object(session.auth, "authenticate", return_value="alice"), \
         patch.object(session.database, "connect", side_effect=lambda *a, **k: connect(*a, **k)), \
         patch.object(session, "migrate_legacy_credits", return_value={"success": False, "message": "pool short"}), \
         patch.object(session.bank, "get_starting_balance", return_value=1000), \
         patch.object(session.io, "echo") as echo:
        assert session.open_session(_args(), MagicMock()) == "alice"
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    assert any("pool short" in str(c.args[0]) for c in echo.call_args_list)
