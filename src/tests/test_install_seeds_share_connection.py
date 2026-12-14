"""The install's seeds run on the install's own connection, so the tables it just created are visible to them.

Regression: create_sawmill, create_market and create_shop_float opened their own connection, which could not see the
building table created on the install's connection, so the install failed with "relation empyre.__building does not exist".
"""

import inspect

from empyre import bank_install, shop_float
from empyre.market import seed as market_seed


def test_create_sawmill_takes_the_install_connection():
    assert "conn" in inspect.signature(bank_install.create_sawmill).parameters


def test_create_market_takes_the_install_connection():
    assert "conn" in inspect.signature(market_seed.create_market).parameters


def test_create_shop_float_takes_the_install_connection():
    assert "conn" in inspect.signature(shop_float.create_shop_float).parameters


def test_create_sawmill_uses_the_passed_connection_not_a_new_one():
    src = inspect.getsource(bank_install.create_sawmill)
    assert "database.connect(args, pool=pool)" not in src


def test_create_market_writes_through_the_generic_helpers_not_raw_sql():
    """The market's rows are written by the same ensure_town_shop and ensure_items the market step uses: one write path,
    and no raw shop SQL left in the seed."""
    src = inspect.getsource(market_seed.create_market)
    assert "insert into shop." not in src
    assert "ensure_items" in src or "items_for_shop" in src


def test_no_install_path_depends_on_the_shared_connection_class():
    import pathlib
    for f in ("src/empyre/shop_float.py", "src/empyre/bank_install.py", "src/empyre/market/seed.py"):
        assert "_shared(" not in pathlib.Path(f).read_text(encoding="utf-8"), f
