"""install/startup.py: the install's schema objects, run as a runmodule step (install.startup).

The module imports the classes, sets the EMPYRE member flag, re-applies the views, moves the objects to zoid6 and grants
the roles. It creates no shop rows: the town shops are the iron_works and market steps, so the shop records are written
once, by the steps that own them.
"""

import importlib
import inspect
from unittest.mock import MagicMock, patch

import pytest

install = importlib.import_module("empyre.install.startup")


def _args():
    return MagicMock(debug=False, databasename="zoid6test")


@pytest.mark.unit
def test_install_takes_conn_from_kwargs_and_refuses_without_it():
    sig = inspect.signature(install.main)
    assert "conn" not in sig.parameters
    with pytest.raises((ValueError, TypeError)):
        install.main(_args())


@pytest.mark.unit
def test_install_creates_no_shop_rows():
    """The town shops are written by the iron_works and market steps, not here."""
    src = inspect.getsource(install)
    assert "ensure_shop_record" not in src
    assert "insert into shop." not in src
    assert "insert into empyre.__shop" not in src


@pytest.mark.unit
def test_install_imports_every_class_on_the_passed_conn():
    conn = MagicMock()
    with patch.object(install, "_import_class", return_value=True) as imp, \
         patch.object(install, "_reapply_views", return_value=True), \
         patch.object(install, "_move_to_owner", return_value=True), \
         patch.object(install, "_grant_roles", return_value=True):
        assert install.main(_args(), conn=conn) is True
    assert imp.call_count == len(install.CLASSES)
    assert all(c.args[1] is conn for c in imp.call_args_list)


@pytest.mark.unit
def test_install_stops_at_the_first_class_that_fails():
    conn = MagicMock()
    with patch.object(install, "_import_class", side_effect=[True, False, True]) as imp, \
         patch.object(install, "_reapply_views", return_value=True) as rv:
        assert install.main(_args(), conn=conn) is False
    assert imp.call_count == 2
    rv.assert_not_called()


@pytest.mark.unit
def test_install_sets_the_empyre_member_flag_on_the_passed_conn():
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch.object(install, "_import_class", return_value=True), \
         patch.object(install, "_reapply_views", return_value=True), \
         patch.object(install, "_move_to_owner", return_value=True), \
         patch.object(install, "_grant_roles", return_value=True):
        install.main(_args(), conn=conn)
    sqls = [c.args[0] for c in cur.execute.call_args_list]
    assert any("engine.member_flag" in s and "EMPYRE" in s for s in sqls)


@pytest.mark.unit
def test_install_does_not_commit_the_callers_session():
    conn = MagicMock()
    with patch.object(install, "_import_class", return_value=True), \
         patch.object(install, "_reapply_views", return_value=True), \
         patch.object(install, "_move_to_owner", return_value=True), \
         patch.object(install, "_grant_roles", return_value=True):
        install.main(_args(), conn=conn)
    conn.commit.assert_not_called()
