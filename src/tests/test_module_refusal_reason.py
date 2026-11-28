"""When a menu cannot run a module, the operator is told why, not a generic "error running submodule".

runmodule reports the reason on the module outcome; the menus print a message for each reason. The reasons are:
  no-access        the module's access() refused this caller
  not-installed    the module cannot be loaded or does not exist
  bad-signature    the module does not match the module contract
  failed           the module ran and returned False

A module that returns True is not an error.
"""

import argparse
import importlib
from unittest.mock import patch

lib = importlib.import_module("empyre.lib")
town_lib = importlib.import_module("empyre.town.lib")


def _args():
    return argparse.Namespace(debug=False, verbose=False, databasename="zoid6test")


def test_access_refusal_is_reported_as_no_access():
    with patch.object(lib, "checkmodule", return_value=False), \
            patch.object(lib, "_check_reason", return_value="no-access"):
        assert lib.refusal_reason(_args(), "maint.listplayers") == "no-access"


def test_a_missing_module_is_reported_as_not_installed():
    with patch.object(lib, "checkmodule", return_value=False), \
            patch.object(lib, "_check_reason", return_value="not-installed"):
        assert lib.refusal_reason(_args(), "nosuch") == "not-installed"


def test_a_bad_signature_is_reported_as_bad_signature():
    with patch.object(lib, "checkmodule", return_value=False), \
            patch.object(lib, "_check_reason", return_value="bad-signature"):
        assert lib.refusal_reason(_args(), "town.lucifersden") == "bad-signature"


def test_the_menu_message_names_the_module_and_the_reason():
    msg = lib.refusal_message("maint.resetempyre", "no-access")
    assert "maint.resetempyre" in msg
    assert "not permitted" in msg.lower()
    assert "error running submodule" not in msg


def test_each_reason_gives_a_distinct_message():
    msgs = {r: lib.refusal_message("m", r) for r in ("no-access", "not-installed", "bad-signature", "failed")}
    assert len(set(msgs.values())) == 4
