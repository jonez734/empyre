"""The sawmill seed (handbook/todo/sawmill.md, step 5): one unowned sawmill at mainland, funded from zoid6_bank.

Runs against zoid6test with scratch rows, removed afterwards. The debit of zoid6_bank and the credit of the building account
are one transaction; a refusal writes nothing. A rerun changes nothing.
"""

import pytest

from bbsengine6 import bank, database
from bbsengine6.bank.account import Account
from empyre import bank_install, buildings

SAWMILL = "sawmill_mainland_1"
POOL = "zoid6_bank"


def _balance(test_args, test_pool, moniker):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select balance from bank.__account where moniker = %s", (moniker,))
            row = cur.fetchone()
            return int(row["balance"]) if row else None


@pytest.fixture
def clean(test_args, test_pool):
    """Scratch rows only. The pool is topped up through a ledger row, never by writing its balance directly, so the
    pool's balance and its ledger still agree after the test. Refuses to run against the install's own database."""
    if test_args.databasename in ("zoid6",):
        pytest.skip("the sawmill fixture never runs against the live database; set EMPORE_TEST_DBNAME to a scratch copy")
    bank.BankService(test_args).account.get_or_create(POOL, 0)
    bank.BankService(test_args).account.get_or_create("barbarians_bank", 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__building where moniker = %s", (SAWMILL,))
            cur.execute("delete from bank.__transaction where accountid in (select id from bank.__account where moniker = %s)",
                        (SAWMILL,))
            cur.execute("delete from bank.__account where moniker = %s", (SAWMILL,))
        c.commit()
    bank.BankService(test_args).add_funds(POOL, 1_000_000, transaction_type="issue", description="sawmill fixture top-up")
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__building where moniker = %s", (SAWMILL,))
            cur.execute("delete from bank.__transaction where accountid in (select id from bank.__account where moniker = %s)",
                        (SAWMILL,))
            cur.execute("delete from bank.__account where moniker = %s", (SAWMILL,))
        c.commit()


def test_the_seed_creates_one_unowned_sawmill_at_mainland(clean, test_args, test_pool):
    result = bank_install.create_sawmill(test_args, pool=test_pool)
    assert result["success"] is True
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select kind, location, bankaccount, ownermoniker from empyre.__building where moniker = %s", (SAWMILL,))
            row = cur.fetchone()
    assert row["kind"] == "sawmill"
    assert row["location"] == "mainland"
    assert row["bankaccount"] == SAWMILL
    assert row["ownermoniker"] is None


def test_the_pool_is_debited_the_configured_credits_and_the_sawmill_gets_the_coins(clean, test_args, test_pool):
    before = _balance(test_args, test_pool, POOL)
    bank_install.create_sawmill(test_args, pool=test_pool)
    seed_credits = buildings.building_seed_credits()
    rate = buildings.credit_to_coin_rate()
    assert _balance(test_args, test_pool, POOL) == before - seed_credits
    assert _balance(test_args, test_pool, SAWMILL) == seed_credits * rate


def test_the_sawmill_account_is_coins_not_credits(clean, test_args, test_pool):
    """A building's coins live in a coins account. The bank's default currency is credits, so the seed must set it."""
    bank_install.create_sawmill(test_args, pool=test_pool)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select currency from bank.__account where moniker = %s", (SAWMILL,))
            assert cur.fetchone()["currency"] == "coins"


def test_a_seeded_sawmill_restores_a_deleted_building_without_refunding(clean, test_args, test_pool):
    """A seed ledger row prevents a second transfer but allows the canonical Building row to be restored."""
    bank_install.create_sawmill(test_args, pool=test_pool)
    before_pool = _balance(test_args, test_pool, POOL)
    before_sawmill = _balance(test_args, test_pool, SAWMILL)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__building where moniker = %s", (SAWMILL,))
        c.commit()
    result = bank_install.create_sawmill(test_args, pool=test_pool)
    assert result["success"] is True
    assert _balance(test_args, test_pool, POOL) == before_pool
    assert _balance(test_args, test_pool, SAWMILL) == before_sawmill
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select kind, location, bankaccount from empyre.__building where moniker = %s", (SAWMILL,))
            row = cur.fetchone()
    assert row == {"kind": "sawmill", "location": "mainland", "bankaccount": SAWMILL}


def test_a_legacy_account_without_a_building_is_adopted_without_refunding(clean, test_args, test_pool):
    """Older installs may have a coins account already; adopting it must not debit the pool again."""
    before_pool = _balance(test_args, test_pool, POOL)
    Account(test_args).ensure(SAWMILL, currency="coins", pool=test_pool)
    bank.BankService(test_args).add_funds(SAWMILL, 12_345, transaction_type="issue",
                                          description="legacy sawmill balance")
    before_sawmill = _balance(test_args, test_pool, SAWMILL)
    result = bank_install.create_sawmill(test_args, pool=test_pool)
    assert result["success"] is True
    assert _balance(test_args, test_pool, POOL) == before_pool
    assert _balance(test_args, test_pool, SAWMILL) == before_sawmill
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select kind, location, bankaccount from empyre.__building where moniker = %s", (SAWMILL,))
            row = cur.fetchone()
    assert row == {"kind": "sawmill", "location": "mainland", "bankaccount": SAWMILL}


def test_a_rerun_changes_nothing(clean, test_args, test_pool):
    bank_install.create_sawmill(test_args, pool=test_pool)
    pool_after_first = _balance(test_args, test_pool, POOL)
    sawmill_after_first = _balance(test_args, test_pool, SAWMILL)
    result = bank_install.create_sawmill(test_args, pool=test_pool)
    assert result["success"] is True
    assert _balance(test_args, test_pool, POOL) == pool_after_first
    assert _balance(test_args, test_pool, SAWMILL) == sawmill_after_first
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count(*) as n from empyre.__building where moniker = %s", (SAWMILL,))
            assert cur.fetchone()["n"] == 1


def test_a_pool_too_short_for_the_seed_is_refused_and_nothing_is_written(clean, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 1 where moniker = %s", (POOL,))
        c.commit()
    result = bank_install.create_sawmill(test_args, pool=test_pool)
    assert result["success"] is False
    assert _balance(test_args, test_pool, POOL) == 1
    assert _balance(test_args, test_pool, SAWMILL) is None
