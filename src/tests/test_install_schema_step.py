"""--install creates the empyre schema before any object is written.

The owner gate (startup/checkempyre.main) creates the schema AUTHORIZATION zoid6 when it is missing, and refuses when a
SECURITY DEFINER helper is owned outside the allow-list. The install runs it as the first step, so the objects step and
every seed have a schema to write into.
"""

import importlib
import inspect
from unittest.mock import MagicMock, patch

import pytest

from empyre import install
from empyre.schema_owner import HELPERS as owner_HELPERS

schema = importlib.import_module("empyre.install.schema")


def _args():
    return MagicMock(debug=False, databasename="zoid6test")


@pytest.mark.unit
def test_schema_is_the_first_install_step():
    assert install.STEPS[0] == "schema"


@pytest.mark.unit
def test_schema_step_provides_the_four_callbacks_with_the_stub_signatures():
    from bbsengine6.module import check_signature, _stub_init, _stub_access, _stub_buildargs, _stub_main

    for name, stub in (("init", _stub_init), ("access", _stub_access),
                       ("buildargs", _stub_buildargs), ("main", _stub_main)):
        check_signature(getattr(schema, name), stub, name=name)


@pytest.mark.unit
def test_schema_step_refuses_without_conn():
    assert "conn" not in inspect.signature(schema.main).parameters
    with pytest.raises((ValueError, TypeError)):
        schema.main(_args())


@pytest.mark.unit
def test_schema_step_creates_the_schema_on_the_passed_conn_when_missing():
    conn = MagicMock()
    with patch.object(schema, "helper_owners", return_value={h: "zoid6" for h in owner_HELPERS}), \
         patch.object(schema.database, "schemaexists", return_value=False), \
         patch.object(schema, "_run_sql") as run:
        assert schema.main(_args(), conn=conn) is True
    assert run.call_args.args[0] is conn
    assert "CREATE SCHEMA empyre AUTHORIZATION zoid6" in run.call_args.args[1]


@pytest.mark.unit
def test_schema_step_fails_when_a_helper_is_owned_outside_the_allow_list():
    with patch.object(schema, "helper_owners", return_value={h: "mallory" for h in owner_HELPERS}):
        assert schema.main(_args(), conn=MagicMock()) is False


@pytest.mark.unit
def test_schema_step_opens_no_session_of_its_own():
    src = inspect.getsource(schema)
    assert "database.connect(" not in src and "getpool(" not in src
