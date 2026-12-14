"""The shop's bank account is created before the shared shop record references it, for any shop.

ensure_shop_record is generic: the account name is a parameter, so the test checks the order of the SQL, not a literal.
"""

import inspect

startup = __import__("importlib").import_module("empyre.startup.main")


def test_the_account_is_created_before_the_shop_record_is_written():
    """The shared record references the account, so the account insert must come before ensure_shop writes it."""
    src = inspect.getsource(startup.ensure_shop_record)
    assert src.index("insert into bank.__account") < src.index("ensure_shop(")


def test_the_account_is_committed_before_the_install_opens_another_connection():
    """fund_app opens its own connection and would wait on an uncommitted account row, so the account must be committed."""
    src = inspect.getsource(startup.ensure_shop_record)
    assert "conn.commit()" in src
    assert src.index("insert into bank.__account") < src.rindex("conn.commit()")
