"""empyre's message identity: the install creates empyre:message, and the feed budget reserves under it.

The old sender empyre-feed is not a member, so the rate-limit foreign key rejected it. The feed now sends as the app identity.
"""

import inspect
from unittest.mock import patch

from empyre import global_channel as gc
from empyre import __main__ as entry


def test_the_feed_reserves_under_the_app_identity():
    assert gc.FEED_SENDER == "empyre:message"


def test_the_install_creates_the_identity_before_the_bank_step():
    """The identity is a step, and it runs before the bank funding step (install order is pinned in STEPS)."""
    from empyre import install

    assert "identity" in install.STEPS
    assert install.STEPS.index("identity") < install.STEPS.index("fund_app")


def test_the_install_step_runs_the_identity_for_empyre(monkeypatch):
    startup_main = __import__("importlib").import_module("empyre.startup.main")  # noqa: F401

    called = []
    monkeypatch.setattr("bbsengine6.member.lib.ensure_app_identity", lambda args, app, **k: called.append(app) or f"{app}:message")
    from empyre import identity

    identity.ensure_empyre_identity(None, pool=None)
    assert called == ["empyre"]
