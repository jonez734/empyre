"""Install helpers for empyre's shops: one town shop, and its items and stock.

Every write runs on the one connection the caller passes (CONN_POOL_PATTERN): the install is a single transaction, so
the caller commits once. bbsengine6 owns the generic rules (the account, the shared shop record); empyre owns the town
row (empyre.__shop) and the item lists. A write that must stop the install raises (raise_on_error=True), rather than
returning False.
"""

from __future__ import annotations

from datetime import datetime, timezone

from bbsengine6 import database
from bbsengine6.bank.account import Account
from bbsengine6.shop import lib as shop_lib

ACCOUNT_CURRENCY = "coins"


def ensure_town_shop(args, moniker: str, location: str, bankaccount: str, modulepath: str, **kwargs) -> None:
    """Create one town shop on the caller's connection: its account, the shared shop record, and the town row.

    Order matters: the account first (the shared record references it), then the shared record, then the town row
    (which references the shared record). A rerun finds each and changes nothing. Raises on a refused input or a
    failed write, so the install stops. Does not commit.
    """
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("ensure_town_shop needs conn= (the install's session)")
    if not isinstance(moniker, str) or not moniker.strip():
        raise ValueError("a town shop needs a moniker")

    Account(args).ensure(bankaccount, currency=ACCOUNT_CURRENCY, conn=conn)
    shop_lib.ensure_shop(conn, moniker, bankaccount, modulepath)
    with conn.cursor() as cur:
        cur.execute(
            "insert into empyre.__shop (moniker, location, datecreated) values (%s, %s, now()) "
            "on conflict (moniker) do nothing",
            (moniker, location),
        )


def ensure_items(args, conn, shop: str, items: dict) -> None:
    """Write a shop's items and their starting stock, once. A row that already exists is left alone.

    ``items`` maps an item moniker to {"price", "buyprice", "stock"}. Items carry no hotkey (a key is menu UI). Stock
    must be zero or more; a negative count is refused before any write. Failed writes raise.
    """
    for name, spec in items.items():
        stock = int(spec.get("stock", 0) or 0)
        if stock < 0:
            raise ValueError(f"{shop} item {name!r} stock must be zero or more, not {stock}")
        database.insert(
            args,
            "shop.__shop_item",
            {
                "moniker": name,
                "status": "open",
                "dateupdated": datetime.now(timezone.utc),
                "modulepath": shop,
                "price": int(spec["price"]),
                "buyprice": int(spec["buyprice"]),
            },
            conn=conn,
            returnid=False,
            commit=False,
            on_conflict="nothing",
            conflict=["moniker"],
            raise_on_error=True,
        )
        database.insert(
            args,
            "shop.__shop_storage",
            {
                "shopmoniker": shop,
                "itemmoniker": name,
                "count": stock,
                "dateupdated": datetime.now(timezone.utc),
                "modulepath": shop,
            },
            conn=conn,
            returnid=False,
            commit=False,
            on_conflict="nothing",
            conflict=["shopmoniker", "itemmoniker"],
            raise_on_error=True,
        )
