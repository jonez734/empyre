"""checkempyre is the schema's write gate: it creates or reassigns the empyre schema to zoid6, and refuses a helper owned
outside the allow-list. Its checks come from the neutral empyre.schema_owner module, so the verify and the gate agree.
"""

import importlib
import inspect
from unittest.mock import MagicMock, patch

import pytest

gate = importlib.import_module("empyre.startup.checkempyre")
owner = importlib.import_module("empyre.schema_owner")


def _args():
    return MagicMock(debug=False, databasename="zoid6test")


@pytest.mark.unit
def test_the_gate_reads_its_checks_from_the_neutral_module():
    assert gate.schema_owner is owner.schema_owner
    assert gate.helper_owners is owner.helper_owners


@pytest.mark.unit
def test_callbacks_match_the_stub_signatures():
    from bbsengine6.module import check_signature, _stub_init, _stub_access, _stub_buildargs, _stub_main

    for name, stub in (("init", _stub_init), ("access", _stub_access),
                       ("buildargs", _stub_buildargs), ("main", _stub_main)):
        check_signature(getattr(gate, name), stub, name=name)


@pytest.mark.unit
def test_buildargs_returns_none_like_the_other_steps():
    assert gate.buildargs(_args()) is None


@pytest.mark.unit
def test_a_helper_owned_outside_the_allow_list_refuses():
    with patch.object(gate, "helper_owners", return_value={h: "mallory" for h in owner.HELPERS}), \
         patch.object(gate.database, "schemaexists", return_value=True):
        assert gate.main(_args(), conn=MagicMock()) is False


@pytest.mark.unit
def test_a_missing_schema_is_created_for_zoid6():
    with patch.object(gate, "helper_owners", return_value={h: "zoid6" for h in owner.HELPERS}), \
         patch.object(gate.database, "schemaexists", return_value=False), \
         patch.object(gate, "_run_sql") as run:
        assert gate.main(_args(), conn=MagicMock()) is True
    assert "CREATE SCHEMA empyre AUTHORIZATION zoid6" in run.call_args.args[1]


@pytest.mark.unit
def test_a_wrong_owner_is_reassigned_to_zoid6():
    with patch.object(gate, "helper_owners", return_value={h: "zoid6" for h in owner.HELPERS}), \
         patch.object(gate.database, "schemaexists", return_value=True), \
         patch.object(gate, "schema_owner", return_value="jam"), \
         patch.object(gate, "_run_sql") as run:
        assert gate.main(_args(), conn=MagicMock()) is True
    assert "ALTER SCHEMA empyre OWNER TO zoid6" in run.call_args.args[1]


@pytest.mark.unit
def test_the_correct_owner_is_left_alone():
    with patch.object(gate, "helper_owners", return_value={h: "zoid6" for h in owner.HELPERS}), \
         patch.object(gate.database, "schemaexists", return_value=True), \
         patch.object(gate, "schema_owner", return_value="zoid6"), \
         patch.object(gate, "_run_sql") as run:
        assert gate.main(_args(), conn=MagicMock()) is True
    run.assert_not_called()


@pytest.mark.unit
def test_the_gate_opens_no_session_of_its_own():
    src = inspect.getsource(gate)
    assert "database.connect(" not in src and "getpool(" not in src
