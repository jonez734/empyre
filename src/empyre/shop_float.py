"""A shop's one-time float from empyre_bank (handbook/todo/shop-float.md). Matches the sawmill: seeded once, never topped up.

The float per shop is shops.<shop>.float in empyre.json (default 1000). The seed debits empyre_bank and credits the shop's own
account in one transaction, and writes a shop_float ledger row tagged to the shop. That row is the "already seeded" marker: a
shop with one is left alone on every later run.
"""

import json
from pathlib import Path

from bbsengine6 import bank, database

from . import building

CONFIG_FILE = "empyre.json"
DEFAULT_FLOAT: int = 1000
POOL = "empyre_bank"


def float_for(shop: str, path=None) -> int:
    """The float for ``shop``, from ``shops.<shop>.float`` in empyre.json. A missing file or key uses DEFAULT_FLOAT."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    entry = (cfg.get("shops") or {}).get(shop) or {}
    raw = entry.get("float", DEFAULT_FLOAT)
    try:
        return int(raw)
    except (TypeError, ValueError):
        return DEFAULT_FLOAT


def create_shop_float(args, shop: str, pool=None, config=None, conn=None) -> dict:
    """Seed ``shop``'s account from empyre_bank, once. One transaction; a rerun finds the marker and changes nothing."""
    amount = float_for(shop, config)
    owned = conn is None
    svc = bank.BankService(args)
    try:
        with database.connect(args, pool=pool, conn=conn) as conn:
            with database.cursor(conn) as cur:
                database.execute(cur, database.query(
                    "select moniker from shop.__shop where moniker = :shop",
                    shop=shop,
                ))
                row = cur.fetchone()
                if row is None:
                    return {"success": False, "message": f"no shop named {shop}"}
            consistency = building.shop_consistency_error(conn, shop)
            if consistency is not None:
                return {"success": False, "message": consistency}
            account = building.bank_account(conn, shop)
            with database.cursor(conn) as cur:
                database.execute(cur, database.query(
                    "select 1 from bank.__transaction where shopmoniker = :shop "
                    "and transactiontype = 'shop_float'",
                    shop=shop,
                ))
                if cur.fetchone() is not None:
                    return {"success": True, "message": f"{shop} already has its float"}
            debit = svc.remove_funds(POOL, amount, transaction_type="shop_float", description=f"float for {shop}", conn=conn)
            if not debit.get("success"):
                _finish(conn, owned, commit=False)
                return {"success": False, "message": debit.get("message", f"{POOL} cannot fund {amount}")}
            svc.add_funds(account, amount, transaction_type="shop_float", description=f"float from {POOL}", conn=conn,
                          shopmoniker=shop)
            _finish(conn, owned, commit=True)
    except Exception as e:
        return {"success": False, "message": str(e).splitlines()[0]}
    return {"success": True, "message": f"{shop} seeded with {amount}", "float": amount}


def _finish(conn, owned: bool, *, commit: bool) -> None:
    """Commit or roll back only a session this step opened. A caller's session is finished by the install."""
    if not owned:
        return
    if commit:
        conn.commit()
    else:
        conn.rollback()
