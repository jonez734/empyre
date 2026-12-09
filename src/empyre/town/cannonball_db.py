"""Database side of cannonball purchase and install (handbook/todo/cannonball-supply.md).

A purchase charges the coins through the bank first; only an accepted charge adds the balls to the player's stock. If
the bank refuses, nothing changes. An install locks the player and the fort, moves balls from the player into the fort
(up to the fort's cap), and commits once.
"""

import json

import psycopg

from bbsengine6 import bank, database

from . import ironworks as cannonballs

# The Iron Works' own bank account. Its coins are the shop's takings. It is created at install (zero balance).
SHOP_ACCOUNT = "ironworks_bank"


# The Iron Works stock lives in empyre.__shop_storage, one row per (shop, item).
SHOP = "ironworks"






def restock(args, item: str, count: int, sysop: bool, pool=None) -> dict:
    """A sysop adds ``count`` of ``item`` to the Iron Works. Writes the stock only; takes no coins."""
    try:
        with database.connect(args, pool=pool) as conn:
            with database.cursor(conn) as cur:
                cur.execute("select count from empyre.__shop_storage where shopmoniker = %s and itemmoniker = %s for update", (SHOP, item))
                row = cur.fetchone()
                if row is None:
                    return {"success": False, "message": f"the Iron Works has no {item}"}
                new = cannonballs.restock(int(row["count"]), count, sysop=sysop)
                cur.execute("update empyre.__shop_storage set count = %s, dateupdated = now() where shopmoniker = %s and itemmoniker = %s", (new, SHOP, item))
            conn.commit()
    except (PermissionError, ValueError) as e:
        return {"success": False, "message": str(e)}
    return {"success": True, "message": f"restocked {count} {item}; now {new}"}




def install_balls(args, playermoniker: str, islandmoniker: str, fortmoniker: str, amount: int, cap: int,
                  pool=None) -> dict:
    """Move up to ``amount`` balls from the player into the fort, never past ``cap``. Refused when the fort is not on
    ``islandmoniker``, or the player does not hold ``amount``."""
    try:
        with database.connect(args, pool=pool) as conn:
            with database.cursor(conn) as cur:
                cur.execute("select islandmoniker, resources from empyre.__fort where moniker = %s for update",
                            (fortmoniker,))
                fort = cur.fetchone()
                if fort is None or fort["islandmoniker"] != islandmoniker:
                    return {"success": False, "message": "that fort is not on this island"}
                cur.execute("select resources from empyre.__player where moniker = %s for update", (playermoniker,))
                player = cur.fetchone()
                pres = dict(player["resources"] or {})
                fres = dict(fort["resources"] or {})
                have = int((pres.get("cannonballs") or {}).get("value") or 0)
                held = int((fres.get("cannonballs") or {}).get("value") or 0)
                left, after = cannonballs.install(have, held, amount, cap)
                pres["cannonballs"] = {"value": left}
                fres["cannonballs"] = {"value": after}
                cur.execute("update empyre.__player set resources = %s where moniker = %s",
                            (json.dumps(pres), playermoniker))
                cur.execute("update empyre.__fort set resources = %s where moniker = %s",
                            (json.dumps(fres), fortmoniker))
            conn.commit()
    except ValueError as e:
        return {"success": False, "message": str(e)}
    return {"success": True, "message": f"installed {after - held} cannonballs in {fortmoniker}"}






def set_owner(args, playermoniker, sysop: bool, pool=None) -> dict:
    """Set the Iron Works' owner to ``playermoniker``. Sysop only. The player must exist; the owner is the one row."""
    if sysop is not True:
        return {"success": False, "message": "only a sysop may set the Iron Works owner"}
    try:
        with database.connect(args, pool=pool) as conn:
            with database.cursor(conn) as cur:
                cur.execute("select 1 from empyre.__player where moniker = %s", (playermoniker,))
                if cur.fetchone() is None:
                    return {"success": False, "message": f"no player named {playermoniker}"}
                cur.execute("update empyre.__shop set ownermoniker = %s, dateupdated = now() where moniker = 'ironworks'",
                            (playermoniker,))
            conn.commit()
    except psycopg.Error as e:  # e.g. the foreign key refusing an unknown owner: report it, do not crash the screen
        return {"success": False, "message": str(e).splitlines()[0]}
    return {"success": True, "message": f"the Iron Works is owned by {playermoniker}"}


# ---- Generic item operations: price and stock come from the item's row (handbook/todo/ironworks-data-driven.md) ----

def _item_row(args, item: str, pool=None):
    """The open item's row (price, buyprice, hotkey), or None when the shop does not sell it."""
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select moniker, price, buyprice, hotkey from empyre.__shop_item "
                        "where moniker = %s and status = 'open'", (item,))
            return cur.fetchone()


class _ShopStock:
    """A shop item's stock row (empyre.__shop_storage) as one side of trade_core.transact.

    The core passes the change in the player's holding. The shop's row moves the other way: a player's buy takes stock
    out of the shop, so the adapter negates the delta. Locked for update.
    """

    def __init__(self, item):
        self.item = item

    def lock(self, conn):
        with database.cursor(conn) as cur:
            cur.execute("select count from empyre.__shop_storage where shopmoniker = %s and itemmoniker = %s for update",
                        (SHOP, self.item))
            if cur.fetchone() is None:
                raise LookupError(f"the Iron Works has no {self.item} stock row")

    def _current(self, conn) -> int:
        with database.cursor(conn) as cur:
            cur.execute("select count from empyre.__shop_storage where shopmoniker = %s and itemmoniker = %s",
                        (SHOP, self.item))
            return int(cur.fetchone()["count"])

    def check(self, conn, delta):
        have = self._current(conn)
        if have - int(delta) < 0:
            return f"the Iron Works has only {have} {self.item} left"
        return None

    def apply(self, conn, delta):
        with database.cursor(conn) as cur:
            cur.execute("update empyre.__shop_storage set count = count - %s, dateupdated = now() "
                        "where shopmoniker = %s and itemmoniker = %s", (int(delta), SHOP, self.item))


class _PlayerItems:
    """The player's items (resources) on the player row. Applies the core's delta as given."""

    def __init__(self, moniker, item):
        self.moniker = moniker
        self.item = item

    def lock(self, conn):
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s for update", (self.moniker,))
            if cur.fetchone() is None:
                raise LookupError("no such player")

    def _held(self, conn) -> int:
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (self.moniker,))
            return int((cur.fetchone()["resources"].get(self.item) or {}).get("value") or 0)

    def check(self, conn, delta):
        have = self._held(conn)
        if have + int(delta) < 0:
            return f"you only have {have} {self.item}"
        return None

    def apply(self, conn, delta):
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (self.moniker,))
            res = dict(cur.fetchone()["resources"] or {})
            res[self.item] = {"value": self._held(conn) + int(delta)}
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps(res), self.moniker))


class _Both:
    """The shop's row and the player's items, moved together. A refusal on either side refuses the whole; an apply
    runs on both, so one connection's rollback undoes both."""

    def __init__(self, shop_stock, items):
        self.shop_stock = shop_stock
        self.items = items

    def lock(self, conn):
        self.shop_stock.lock(conn)
        self.items.lock(conn)

    def check(self, conn, delta):
        refusal = self.shop_stock.check(conn, delta)
        if refusal is not None:
            return refusal
        return self.items.check(conn, delta)

    def apply(self, conn, delta):
        self.shop_stock.apply(conn, delta)
        self.items.apply(conn, delta)


def clear_owner(args, sysop: bool, pool=None) -> dict:
    """Clear the Iron Works' owner: the shop is unowned. Sysop only."""
    if sysop is not True:
        return {"success": False, "message": "only a sysop may change the Iron Works owner"}
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("update empyre.__shop set ownermoniker = null, dateupdated = now() where moniker = 'ironworks'")
        conn.commit()
    return {"success": True, "message": "the Iron Works has no owner"}


def _price_column(direction: str) -> str:
    return "price" if direction == "buy" else "buyprice"


def _shop_trade(args, playermoniker: str, item: str, count: int, direction: str, confirmed_unit: int, pool=None) -> dict:
    """One buy or sell for the Iron Works in one transaction through trade_core. The shop charges no fee.

    The price is read here, inside the transaction, under the item's stock lock, and compared with the unit price the
    player confirmed. A sysop edit made after the confirm therefore refuses the sale: nothing is written, and the player
    must confirm again. A refusal or an error rolls the whole thing back.
    """
    from empyre import trade_core
    if int(count) < 1:
        return {"success": False, "message": "at least one"}
    column = _price_column(direction)
    with database.connect(args, pool=pool) as conn:
        try:
            shop_stock = _ShopStock(item)
            items = _PlayerItems(playermoniker, item)
            items.lock(conn)
            shop_stock.lock(conn)
            with database.cursor(conn) as cur:
                cur.execute(f"select {column} as unit from empyre.__shop_item where moniker = %s and status = 'open'",
                            (item,))
                row = cur.fetchone()
            if row is None:
                conn.rollback()
                return {"success": False, "message": f"the Iron Works does not trade {item}"}
            current_unit = int(row["unit"])
            if current_unit != int(confirmed_unit):
                conn.rollback()
                return {"success": False,
                        "message": f"the price changed to {current_unit} each; confirm again",
                        "price_changed": True, "unit": current_unit}
            result = trade_core.transact(
                conn, args,
                moniker=playermoniker, item=item, count=count, direction=direction, price=current_unit,
                fee_percent=0, counterparty=SHOP_ACCOUNT,
                stock=_Both(shop_stock, items), shopmoniker=SHOP,
            )
        except LookupError as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        except Exception:
            conn.rollback()
            raise
        if result["success"]:
            conn.commit()
        else:
            conn.rollback()
    return result


def buy_item(args, playermoniker: str, item: str, count: int, confirmed_unit: int, pool=None) -> dict:
    """The player buys ``count`` of ``item`` at the unit price they confirmed. Refused if the price has changed."""
    return _shop_trade(args, playermoniker, item, count, "buy", confirmed_unit, pool=pool)


def sell_item(args, playermoniker: str, item: str, count: int, confirmed_unit: int, pool=None) -> dict:
    """The player sells ``count`` of ``item`` at the buy-back price they confirmed. Refused if the price has changed."""
    return _shop_trade(args, playermoniker, item, count, "sell", confirmed_unit, pool=pool)


def restock_item(args, item: str, count: int, sysop: bool, pool=None) -> dict:
    """A sysop adds ``count`` of ``item`` to the shop's stock. Takes no coins. Refused for anyone else."""
    if _item_row(args, item, pool=pool) is None:
        return {"success": False, "message": f"the Iron Works does not sell {item}"}
    return restock(args, item, count, sysop=sysop, pool=pool)
