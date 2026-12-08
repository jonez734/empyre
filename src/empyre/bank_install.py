"""empyre's share of zoid6's install-time bank allocation, and the step that funds empyre_bank with it.

The pool and per-app amounts are zoid6's (zoid6.json, bank_accounts). empyre reads its own amount from there and
funds empyre_bank from zoid6_bank, through bbsengine6's install_app_account, which is idempotent. The step refuses
first when zoid6_bank has no pool, which means ``zoid6 --install`` has not run.
"""

from __future__ import annotations

import argparse
from typing import Any

from bbsengine6 import bank, io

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


def create_iron_works(args, conn=None, config=None) -> dict:
    """Create the Iron Works' bank account at zero, and its stock rows at the configured starting counts
    (ironworks.start_* in zoid6.json). The shop earns its coins from sales, so the account is not funded from the pool. A rerun
    finds the account and the stock rows and changes nothing."""
    from empyre.town import ironworks

    svc = bank.BankService(args)
    svc.account.get_or_create(IRON_WORKS_ACCOUNT, 0)
    start = ironworks.starting_stock(config)
    if conn is not None:
        with conn.cursor() as cur:
            for item, count in start.items():
                cur.execute(
                    "insert into empyre.__shop_item (moniker, location, status, dateupdated, modulepath) "
                    "values (%s, %s, %s, now(), %s) on conflict (moniker) do nothing",
                    (item, "town", "open", "ironworks_screen"),
                )
                cur.execute(
                    "insert into empyre.__shop_storage (shopmoniker, itemmoniker, count, dateupdated) "
                    "values (%s, %s, %s, now()) on conflict do nothing",
                    (IRON_WORKS_SHOP, item, count),
                )
    if conn is not None:
        # The Iron Works shop record (empyre.__shop). Created once, with no owner; a rerun leaves it alone.
        with conn.cursor() as cur:
            cur.execute(
                "insert into empyre.__shop (moniker, location, status, ownermoniker, dateupdated, modulepath) "
                "values (%s, %s, %s, %s, now(), %s) on conflict (moniker) do nothing",
                (IRON_WORKS_SHOP, "town", "open", None, "ironworks_screen"),
            )
    return {"success": True, "message": f"{IRON_WORKS_ACCOUNT} ready"}
