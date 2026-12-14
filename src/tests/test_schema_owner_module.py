"""The owner check is read by both the verify and the schema step, so it lives in a neutral module both import.

empyre/schema_owner.py holds the read-only checks only: the owner of the empyre schema, and the owner of each
SECURITY DEFINER helper. It changes nothing. The schema step owns the writes (create and reassign).
"""

import importlib
import inspect
from pathlib import Path
from unittest.mock import MagicMock

import pytest

owner = importlib.import_module("empyre.schema_owner")


@pytest.mark.unit
def test_the_module_writes_nothing():
    src = inspect.getsource(owner)
    assert "CREATE SCHEMA" not in src
    assert "ALTER SCHEMA" not in src
    assert "_run_sql" not in src


@pytest.mark.unit
def test_schema_owner_reads_the_owner_of_empyre():
    conn = MagicMock()
    cur = MagicMock()
    cur.fetchone.return_value = ("zoid6",)
    conn.cursor.return_value.__enter__.return_value = cur
    assert owner.schema_owner(conn) == "zoid6"


@pytest.mark.unit
def test_schema_owner_is_none_when_the_schema_is_missing():
    conn = MagicMock()
    cur = MagicMock()
    cur.fetchone.return_value = None
    conn.cursor.return_value.__enter__.return_value = cur
    assert owner.schema_owner(conn) is None


@pytest.mark.unit
def test_helper_owners_names_every_helper_in_the_allow_list_check():
    assert owner.HELPERS and all("." in h for h in owner.HELPERS)
    assert set(owner.ACCEPTABLE_HELPER_OWNERS) == {"zoid6", "postgres"}


@pytest.mark.unit
def test_helper_owners_reads_each_helper_on_the_passed_conn():
    conn = MagicMock()
    cur = MagicMock()
    cur.fetchone.return_value = ("zoid6",)
    conn.cursor.return_value.__enter__.return_value = cur
    result = owner.helper_owners(conn)
    assert set(result) == set(owner.HELPERS)
    assert all(v == "zoid6" for v in result.values())


@pytest.mark.unit
def test_the_module_opens_no_session_of_its_own():
    src = inspect.getsource(owner)
    assert "database.connect(" not in src and "getpool(" not in src
