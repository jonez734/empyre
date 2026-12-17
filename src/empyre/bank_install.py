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
    """Compatibility helper: create the Iron Works Building/Shop and seed its configured items, without a float."""
    from bbsengine6 import database

    from .install.helpers import ensure_items, ensure_town_shop

    account = ironworks_seed.counterparty(config)
    items = ironworks_seed.seed_items(config)
    owned = conn is None
    with database.connect(args, conn=conn) as session:
        ensure_town_shop(args, IRON_WORKS_SHOP, "town", account, "ironworks.main",
                         kind="ironworks", building_location="town", conn=session)
        ensure_items(args, session, IRON_WORKS_SHOP, items)
        if owned:
            session.commit()
    return {"success": True, "message": f"{account} ready"}


def _first(row):
    """The first column of a row, whether the cursor returns dicts or tuples."""
    return next(iter(row.values())) if isinstance(row, dict) else row[0]


def set_empyre_currency(conn, args=None) -> dict:
    """Set empyre's accounts to coins: the shop and barbarian accounts, and each empyre player's account unless the same
    account is also a casino player's (a shared account keeps its currency until its owner splits it). Idempotent."""
    from bbsengine6 import database
    from bbsengine6.bank.account import set_currency_guarded
    from . import trade_config

    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select membermoniker from empyre.__player where membermoniker is not null"
        ))
        empyre_members = [_first(r) for r in cur.fetchall()]
        # casino is installed after empyre on a from-scratch build, so its player table may not exist yet. Then no
        # casino player shares an account, and the set is empty.
        database.execute(cur, database.query("select to_regclass('casino.__player') is not null as exists"))
        casino_exists = _first(cur.fetchone())
        casino_members = set()
        if casino_exists:
            database.execute(cur, database.query(
                "select membermoniker from casino.__player where membermoniker is not null"
            ))
            casino_members = {_first(r) for r in cur.fetchall()}
        database.execute(cur, database.query("select bankaccount from empyre.__building"))
        building_accounts = [_first(r) for r in cur.fetchall()]
        named = dict.fromkeys([
            "empyre_bank",
            trade_config.counterparty(),
            ironworks_seed.counterparty(),
            IRON_WORKS_ACCOUNT,
            "barbarians_bank",
            *building_accounts,
        ])
        players = [m for m in empyre_members if m not in casino_members]
    result = set_currency_guarded(args, conn, list(named) + players, "coins")
    changed = int(result.get("changed", 0))
    return {"success": result.get("success") is True, "changed": changed,
            "message": f"empyre accounts are coins ({changed} changed)"}


SAWMILL_MONIKER = "sawmill_mainland_1"


def create_sawmill(args, pool=None, conn=None) -> dict:
    """Compatibility wrapper: seed the default Sawmill through the Building API."""
    from . import building, buildings

    return building.seed_from_pool(
        args,
        SAWMILL_MONIKER,
        kind="sawmill",
        location="mainland",
        pool_account=POOL_ACCOUNT,
        seed_credits=buildings.building_seed_credits(),
        coin_rate=buildings.credit_to_coin_rate(),
        pool=pool,
        conn=conn,
    )
