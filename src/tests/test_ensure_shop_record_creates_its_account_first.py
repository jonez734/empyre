"""The Iron Works shop row references ironworks_bank, so the account must exist before the row is written. On a
from-scratch install the shop record is written before create_iron_works runs, so ensure_shop_record creates the account."""

import inspect

from empyre.startup import main as startup


def test_the_account_is_created_before_the_shop_record_is_written():
    src = inspect.getsource(startup.ensure_shop_record)
    assert "ironworks_bank" in src
    assert src.index("insert into bank.__account") < src.index("insert into shop.__shop")


def test_the_account_is_committed_before_the_install_opens_another_connection():
    """fund_app opens its own connection and would wait on an uncommitted account row, so the account must be committed."""
    src = inspect.getsource(startup.ensure_shop_record)
    assert src.index("insert into bank.__account") < src.index("commit") if "commit" in src else False
    assert "conn.commit()" in src
