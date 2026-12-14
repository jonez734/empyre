"""set_empyre_currency runs before casino is installed on a from-scratch build, when casino.__player does not exist yet.
A missing casino schema means no casino players, so no account is shared and empyre's accounts still become coins."""

from unittest.mock import MagicMock

from empyre import bank_install


class _Cur:
    def __init__(self, casino_exists):
        self.casino_exists = casino_exists
        self.executed = []
        self._rows = []
        self._one = None
        self.rowcount = 0

    def execute(self, sql, params=None):
        self.executed.append(sql)
        if "to_regclass('casino.__player')" in sql:
            self._rows = [(self.casino_exists,)]
            self._one = (self.casino_exists,)
            return
        if "casino.__player" in sql and "membermoniker" in sql:
            if not self.casino_exists:
                raise RuntimeError('relation "casino.__player" does not exist')
            self._rows = []
            return
        if "empyre.__player" in sql:
            self._rows = [("zz_p1",)]
        else:
            self._rows = []

    def fetchone(self):
        return self._one

    def fetchall(self):
        return self._rows

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _conn(casino_exists):
    cur = _Cur(casino_exists)
    conn = MagicMock()
    conn.cursor.return_value = cur
    return conn, cur


def test_it_succeeds_when_the_casino_schema_does_not_exist_yet():
    conn, cur = _conn(casino_exists=False)
    assert bank_install.set_empyre_currency(conn)["success"] is True


def test_with_no_casino_schema_every_empyre_account_is_set_to_coins():
    conn, cur = _conn(casino_exists=False)
    bank_install.set_empyre_currency(conn)
    assert any("set currency = 'coins'" in q for q in cur.executed)
