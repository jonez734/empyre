"""Two shops on one bank account stay apart: the shared-ledger filter and the generic office do not mix them up.

Runs against zoid6test with a scratch shop (zz_market) on barbarians_bank, removed afterwards. Nothing names the shop;
the same generic code serves both."""

import argparse
import getpass
import json

import pytest

from bbsengine6 import bank, database
from bbsengine6.shop import ledger, record

SCRATCH = "zz_market"


def make_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--debug", action="store_true", default=False)
    database.buildargdatabasegroup(parser, {
        "databasename": "zoid6test", "databasehost": "/var/run/postgresql", "databaseport": 5432,
        "databaseuser": getpass.getuser(), "databasepassword": None,
    })
    return parser.parse_args([])


@pytest.fixture
def two_shops():
    args = make_args()
    with database.connect(args) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into bank.__account (moniker, balance, currency) values ('barbarians_bank', 0, 'coins') "
                        "on conflict (moniker) do nothing")
            cur.execute("insert into shop.__shop (moniker, bankaccount, status) values (%s, 'barbarians_bank', 'open') "
                        "on conflict (moniker) do nothing", (SCRATCH,))
        c.commit()
    yield args
    with database.connect(args) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SCRATCH,))
            cur.execute("delete from shop.__shop where moniker = %s", (SCRATCH,))
        c.commit()


def test_the_scratch_shop_reads_its_bank_account_from_the_shared_record(two_shops):
    with database.connect(two_shops) as c:
        assert record.bank_account(c, SCRATCH) == "barbarians_bank"


def test_a_ledger_row_for_one_shop_does_not_show_under_the_other(two_shops):
    with database.connect(two_shops) as c:
        with database.cursor(c) as cur:
            cur.execute("select id from bank.__account where moniker = 'barbarians_bank'")
            account_id = cur.fetchone()["id"]
            cur.execute("insert into bank.__transaction (accountid, amount, transactiontype, shopmoniker, description) "
                        "values (%s, 3, 'shop_sale', %s, 'sold 3')", (account_id, SCRATCH))
        c.commit()
        mine = ledger.entries(c, SCRATCH, limit=50)
        theirs = ledger.entries(c, "ironworks", limit=50)
    assert any(r["description"] == "sold 3" for r in mine)
    assert not any(r["description"] == "sold 3" for r in theirs)
