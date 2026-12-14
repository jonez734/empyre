"""install.objects: the install's object step. It imports empyre's classes into zoid6, sets the member flag, re-applies
the views, and hands the objects to zoid6. It is the step that used to be startup/install (install.startup).

Pinned here: the step is named objects, it provides the four callbacks, it creates no shop row, and nothing in the
install imports from empyre.startup except the schema step's owner gate and the shared CLASSES list.
"""

import importlib
import inspect
from unittest.mock import MagicMock, patch

import pytest

from empyre import install

objects = importlib.import_module("empyre.install.objects")


def _args():
    return MagicMock(debug=False, databasename="zoid6test")


@pytest.mark.unit
def test_the_step_is_named_objects_and_no_step_is_named_startup_install():
    assert "objects" in install.STEPS
    assert "startup" not in install.STEPS  # the verify is not an install step; run_install runs it last
    assert not hasattr(importlib.import_module("empyre.install"), "startup_install")
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("empyre.install.startup")


@pytest.mark.unit
def test_the_objects_step_provides_the_four_callbacks_with_the_stub_signatures():
    from bbsengine6.module import check_signature, _stub_init, _stub_access, _stub_buildargs, _stub_main

    for name, stub in (("init", _stub_init), ("access", _stub_access),
                       ("buildargs", _stub_buildargs), ("main", _stub_main)):
        check_signature(getattr(objects, name), stub, name=name)


@pytest.mark.unit
def test_objects_takes_conn_from_kwargs_and_refuses_without_it():
    assert "conn" not in inspect.signature(objects.main).parameters
    with pytest.raises((ValueError, TypeError)):
        objects.main(_args())


@pytest.mark.unit
def test_objects_creates_no_shop_rows():
    src = inspect.getsource(objects)
    assert "ensure_shop_record" not in src
    assert "insert into shop." not in src
    assert "insert into empyre.__shop" not in src


@pytest.mark.unit
def test_objects_imports_every_class_on_the_passed_conn():
    conn = MagicMock()
    with patch.object(objects, "_import_class", return_value=True) as imp, \
         patch.object(objects, "_reapply_views", return_value=True), \
         patch.object(objects, "_move_to_owner", return_value=True), \
         patch.object(objects, "_grant_roles", return_value=True):
        assert objects.main(_args(), conn=conn) is True
    assert imp.call_count == len(objects.CLASSES)
    assert all(c.args[1] is conn for c in imp.call_args_list)


@pytest.mark.unit
def test_objects_stops_at_the_first_failing_class():
    conn = MagicMock()
    with patch.object(objects, "_import_class", side_effect=[True, False, True]) as imp, \
         patch.object(objects, "_reapply_views", return_value=True) as rv:
        assert objects.main(_args(), conn=conn) is False
    assert imp.call_count == 2
    rv.assert_not_called()


@pytest.mark.unit
def test_objects_sets_the_empyre_member_flag_on_the_passed_conn():
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch.object(objects, "_import_class", return_value=True), \
         patch.object(objects, "_reapply_views", return_value=True), \
         patch.object(objects, "_move_to_owner", return_value=True), \
         patch.object(objects, "_grant_roles", return_value=True):
        objects.main(_args(), conn=conn)
    assert any("engine.member_flag" in str(c.args[0]) and "EMPYRE" in str(c.args[0])
               for c in cur.execute.call_args_list)


@pytest.mark.unit
def test_objects_does_not_commit_the_callers_session():
    conn = MagicMock()
    with patch.object(objects, "_import_class", return_value=True), \
         patch.object(objects, "_reapply_views", return_value=True), \
         patch.object(objects, "_move_to_owner", return_value=True), \
         patch.object(objects, "_grant_roles", return_value=True):
        objects.main(_args(), conn=conn)
    conn.commit.assert_not_called()


@pytest.mark.unit
def test_objects_opens_no_session_of_its_own():
    src = inspect.getsource(objects)
    assert "database.connect(" not in src and "getpool(" not in src
