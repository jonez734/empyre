"""empyre's share of zoid6's install-time bank allocation, and the step that funds empyre_bank with it.

The pool and per-app amounts are zoid6's (zoid6.json, bank_accounts). empyre reads its own amount from there and
funds empyre_bank from zoid6_bank, through bbsengine6's install_app_account, which is idempotent. The step refuses
first when zoid6_bank has no pool, which means ``zoid6 --install`` has not run.
"""

from __future__ import annotations

import argparse
from typing import Any

from bbsengine6 import bank, io

from empyre.town.ironworks import seed as ironworks_seed

APP = "empyre"
POOL_ACCOUNT = "zoid6_bank"


def zoid6_allocation() -> dict:
    """zoid6's allocation (pool and per-app amounts), read from zoid6's config."""
    from zoid6 import bank_allocation

    return bank_allocation.load()


def amount_for(app: str, allocation: dict | None = None) -> int:
    """The amount ``app`` is given. An app missing from the allocation is an error, not a zero."""
    alloc = allocation if allocation is not None else zoid6_allocation()
    return int(alloc["apps"][app])


def fund_app(args: argparse.Namespace, app: str = APP, *, allocation: dict | None = None) -> dict:
    """Fund ``<app>_bank`` from zoid6_bank. Refuses when zoid6_bank has no pool yet."""
    alloc = allocation if allocation is not None else zoid6_allocation()
    svc = bank.BankService(args)
    if svc.get_balance(POOL_ACCOUNT) <= 0:
        io.echo(f"{app} --install: {POOL_ACCOUNT} has no pool; run 'zoid6 --install' first", level="error")
        return {"success": False, "message": "zoid6 --install has not run"}
    # allocate() moves money between existing accounts only, so the app account is created here (zero balance) before
    # it is funded. Account.get_or_create is on svc.account, not on the service.
    svc.account.get_or_create(f"{app.strip()}_bank", 0)
    result = svc.install_app_account(app, amount_for(app, alloc), pool=POOL_ACCOUNT)
    if not result.get("success"):
        io.echo(f"{app} --install: bank funding failed: {result.get('message')}", level="error")
        return {"success": False, "message": result.get("message", "funding failed")}
    return result


IRON_WORKS_ACCOUNT = "ironworks_bank"
IRON_WORKS_SHOP = "ironworks"


def create_counterparty_accounts(args, config=None) -> dict:
    """Create each trading counterparty account named in config at zero, once: the barbarians (trade()) and the Iron Works.
    A rerun finds each account and changes nothing. The accounts are not funded; they hold what they take in."""
    from . import trade_config
    svc = bank.BankService(args)
    names = {"barbarians_bank", trade_config.counterparty(config)}
    try:
        from empyre.town.ironworks import seed as _seed
        names.add(_seed.counterparty(config))
    except Exception:
        names.add(IRON_WORKS_ACCOUNT)
    for name in sorted(names):
        svc.account.get_or_create(name, 0)
    return {"success": True, "message": "counterparty accounts ready", "accounts": sorted(names)}


def create_iron_works(args, conn=None, config=None) -> dict:
    """Create the Iron Works' bank account at zero, and its stock rows at the configured starting counts
    (ironworks.start_* in zoid6.json). The shop earns its coins from sales, so the account is not funded from the pool. A rerun
    finds the account and the stock rows and changes nothing."""
    svc = bank.BankService(args)
    svc.account.get_or_create(IRON_WORKS_ACCOUNT, 0)
    items = ironworks_seed.seed_items(config)
    if conn is not None:
        ironworks_seed.write_items(conn, items)
    return {"success": True, "message": f"{IRON_WORKS_ACCOUNT} ready"}


def _first(row):
    """The first column of a row, whether the cursor returns dicts or tuples."""
    return row["membermoniker"] if isinstance(row, dict) else row[0]


def set_empyre_currency(conn) -> dict:
    """Set empyre's accounts to coins: the shop and barbarian accounts, and each empyre player's account unless the same
    account is also a casino player's (a shared account keeps its currency until its owner splits it). Idempotent."""
    with conn.cursor() as cur:
        cur.execute("select membermoniker from empyre.__player where membermoniker is not null")
        empyre_members = [_first(r) for r in cur.fetchall()]
        # casino is installed after empyre on a from-scratch build, so its player table may not exist yet. Then no
        # casino player shares an account, and the set is empty.
        cur.execute("select to_regclass('casino.__player') is not null")
        casino_exists = _first(cur.fetchone())
        casino_members = set()
        if casino_exists:
            cur.execute("select membermoniker from casino.__player where membermoniker is not null")
            casino_members = {_first(r) for r in cur.fetchall()}
        named = ["empyre_bank", IRON_WORKS_ACCOUNT, "barbarians_bank"]
        players = [m for m in empyre_members if m not in casino_members]
        for account in named + players:
            cur.execute("update bank.__account set currency = 'coins' where moniker = %s and currency <> 'coins'",
                        (account,))
    return {"success": True, "message": "empyre accounts are coins"}


SAWMILL_MONIKER = "sawmill_mainland_1"


class _shared:
    """The caller's connection when one is given (the install's, so it sees the tables it created and commits with the
    install); otherwise a new one that is committed on exit. Used by the install seeds."""

    def __init__(self, args, pool, conn):
        self.args, self.pool, self.conn = args, pool, conn
        self._own = None

    def __enter__(self):
        from bbsengine6 import database

        if self.conn is not None:
            return self.conn
        self._own = database.connect(self.args, pool=self.pool)
        return self._own.__enter__()

    def __exit__(self, *exc):
        if self._own is not None:
            return self._own.__exit__(*exc)
        return False


def create_sawmill(args, pool=None, conn=None) -> dict:
    """Seed the one default sawmill: unowned, at mainland, with its own account funded from zoid6_bank.

    One transaction. Debits ``bank.building_seed_credits`` from zoid6_bank and credits credits x
    ``bank.credit_to_coin_rate`` coins to the sawmill's account, and inserts the building row. A sawmill that already exists
    is left alone, so a rerun changes nothing. A pool too short for the seed is refused with nothing written.
    """
    from bbsengine6 import database

    from . import buildings

    seed_credits = buildings.building_seed_credits()
    coins = seed_credits * buildings.credit_to_coin_rate()
    svc = bank.BankService(args)
    svc.account.get_or_create(POOL_ACCOUNT, 0)
    owned = conn is None
    try:
        with _shared(args, pool, conn) as conn:
            with database.cursor(conn) as cur:
                # Seeded once: the building row, the sawmill's account, or its seed ledger row means it was seeded already.
                # Checking only the building row let a deleted row seed the sawmill a second time.
                cur.execute(
                    "select exists (select 1 from empyre.__building where moniker = %s) "
                    "or exists (select 1 from bank.__account where moniker = %s) "
                    "or exists (select 1 from bank.__transaction t join bank.__account a on a.id = t.accountid "
                    "where a.moniker = %s and t.transactiontype = 'building_seed') as seeded",
                    (SAWMILL_MONIKER, SAWMILL_MONIKER, SAWMILL_MONIKER),
                )
                if cur.fetchone()["seeded"]:
                    return {"success": True, "message": f"{SAWMILL_MONIKER} already exists"}
            debit = svc.remove_funds(POOL_ACCOUNT, seed_credits, transaction_type="building_seed",
                                     description=f"seed {SAWMILL_MONIKER}", conn=conn)
            if not debit.get("success"):
                _finish(conn, owned, commit=False)
                return {"success": False, "message": debit.get("message", "pool debit refused")}
            # The building's coins live in a coins account. get_or_create would make it credits (the bank default), so set it.
            with database.cursor(conn) as cur:
                cur.execute(
                    "insert into bank.__account (moniker, balance, currency) values (%s, 0, 'coins') "
                    "on conflict (moniker) do nothing",
                    (SAWMILL_MONIKER,),
                )
            svc.add_funds(SAWMILL_MONIKER, coins, transaction_type="building_seed",
                          description=f"seeded from {seed_credits} credits", conn=conn)
            with database.cursor(conn) as cur:
                cur.execute(
                    "insert into empyre.__building (moniker, kind, location, bankaccount) "
                    "values (%s, 'sawmill', 'mainland', %s)",
                    (SAWMILL_MONIKER, SAWMILL_MONIKER),
                )
            _finish(conn, owned, commit=True)
    except Exception as e:
        return {"success": False, "message": str(e).splitlines()[0]}
    return {"success": True, "message": f"{SAWMILL_MONIKER} seeded with {coins} coins", "coins": coins}


def _finish(conn, owned: bool, *, commit: bool) -> None:
    """Commit or roll back only a session this step opened. A caller's session is the caller's to finish, so a later
    failure in the install undoes this step's writes with the rest."""
    if not owned:
        return
    if commit:
        conn.commit()
    else:
        conn.rollback()