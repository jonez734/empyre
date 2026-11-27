"""empyre's start authenticates through bed and uses that member; it no longer starts a bbsengine6 session.

Written before the change: main() calls session.start() and member.getcurrentmoniker() today.
"""

import importlib
import inspect

main_mod = importlib.import_module("empyre.main")


def test_main_does_not_start_a_bbsengine6_session():
    src = inspect.getsource(main_mod.main)
    assert "session.start(" not in src


def test_main_authenticates_through_bed():
    src = inspect.getsource(main_mod.main)
    assert "auth.authenticate(" in src


def test_main_takes_the_member_from_the_authentication_not_the_os():
    src = inspect.getsource(main_mod.main)
    assert "member.getcurrentmoniker(" not in src
