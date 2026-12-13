"""Database side of cannonball purchase and install (handbook/todo/cannonball-supply.md).

A purchase charges the coins through the bank first; only an accepted charge adds the balls to the player's stock. If
the bank refuses, nothing changes. An install locks the player and the fort, moves balls from the player into the fort
(up to the fort's cap), and commits once.
"""

import json

import psycopg

from bbsengine6 import bank, database

from bbsengine6.shop import stock as shop_stock

from ...fort import cannonball as fortball  # noqa: F401
from ...fort import lib as fortlib  # noqa: F401

# The Iron Works' own bank account (its coins are the shop's takings) and moniker come from ironworks, defined once.
# The Iron Works stock lives in shop.__shop_storage (bbsengine6), one row per (shop, item).
from . import lib as _lib

SHOP = _lib.SHOP
SHOP_ACCOUNT = _lib.SHOP_ACCOUNT






def set_owner(args, playermoniker, sysop: bool, pool=None) -> dict:
    """Set the Iron Works' owner to ``playermoniker``. Sysop only. The owner lives in the shared shop record (shop.__shop);
    the generic owner module checks the player exists and writes that row."""
    from bbsengine6.shop import owner as shop_owner
    if sysop is not True:
        return {"success": False, "message": "only a sysop may set the Iron Works owner"}
    try:
        with database.connect(args, pool=pool) as conn:
            result = shop_owner.assign(conn, SHOP, playermoniker, sysop=True)
            if result["success"]:
                conn.commit()
            else:
                conn.rollback()
    except psycopg.Error as e:  # report a refused write; do not crash the screen
        return {"success": False, "message": str(e).splitlines()[0]}
    if not result["success"]:
        return result
    return {"success": True, "message": f"the Iron Works is owned by {playermoniker}"}


# ---- Generic item operations: price and stock come from the item's row (handbook/todo/ironworks-data-driven.md) ----

def _item_row(args, item: str, pool=None):
    """The open item's row (price, buyprice, hotkey), or None when the shop does not sell it."""
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select moniker, price, buyprice, hotkey from shop.__shop_item "
                        "where moniker = %s and status = 'open'", (item,))
            return cur.fetchone()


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


def clear_owner(args, sysop: bool, pool=None) -> dict:
    """Clear the Iron Works' owner: the shop is unowned. Sysop only. Written to the shared shop record."""
    from bbsengine6.shop import owner as shop_owner
    if sysop is not True:
        return {"success": False, "message": "only a sysop may change the Iron Works owner"}
    with database.connect(args, pool=pool) as conn:
        result = shop_owner.clear(conn, SHOP, sysop=True)
        conn.commit()
    return {"success": result["success"], "message": "the Iron Works has no owner"}


def _price_column(direction: str) -> str:
    return "price" if direction == "buy" else "buyprice"


class _NoStock:
    """A stock adapter that moves nothing. Inside the coin leg, trade_core must not touch the shop's stock: the shop's
    side (price, stock) is moved once, by bbsengine6's shop trade. The coin leg only moves the bank."""

    def lock(self, conn):
        return None

    def check(self, conn, delta):
        return None

    def apply(self, conn, delta):
        return None


def _refusal(err) -> dict:
    """The menu's refusal shape for a bbsengine6 TradeRefused. A moved price carries the new unit so the player confirms."""
    out = {"success": False, "message": str(err)}
    if getattr(err, "price_changed", False):
        out["price_changed"] = True
        out["unit"] = err.unit
    return out


def _shop_trade(args, playermoniker: str, item: str, count: int, direction: str, confirmed_unit: int, pool=None) -> dict:
    """One buy or sell for the Iron Works in one transaction. The shop's side is bbsengine6's shop trade: it reads the
    price under the stock lock, refuses a moved price, and moves the shop's stock. This function locks the player's
    items, and the coin leg (trade_core) moves the coins with the shop as counterparty. The shop charges no fee.

    A refusal or an error rolls the whole thing back, so the stock, the coins and the player's items stay consistent.
    """
    from bbsengine6.shop import trade as shop_trade
    from empyre import trade_core
    if int(count) < 1:
        return {"success": False, "message": "at least one"}
    trade = shop_trade.buy if direction == "buy" else shop_trade.sell
    with database.connect(args, pool=pool) as conn:
        try:
            items = _PlayerItems(playermoniker, item)
            items.lock(conn)

            def coin_leg(total, leg_direction):
                # The coins only: a unit price of 1 and this count gives the total. The stock is not moved here.
                return trade_core.transact(
                    conn, args,
                    moniker=playermoniker, item=item, count=1, direction=leg_direction, price=total,
                    fee_percent=0, counterparty=SHOP_ACCOUNT,
                    stock=_NoStock(), shopmoniker=SHOP,
                )

            result = trade(conn, SHOP, item, count, confirmed_unit, coin_leg)
            # The player's side: a buy adds the items to the player, a sell takes them away. Applied only after the
            # shop's side and the coins succeeded, so a refusal above leaves the player's items unchanged.
            items.apply(conn, int(count) if direction == "buy" else -int(count))
            conn.commit()
            return {"success": True, "message": result["message"], "stock": None}
        except shop_trade.TradeRefused as e:
            conn.rollback()
            return _refusal(e)
        except LookupError as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        except Exception:
            conn.rollback()
            raise


def buy_item(args, playermoniker: str, item: str, count: int, confirmed_unit: int, pool=None) -> dict:
    """The player buys ``count`` of ``item`` at the unit price they confirmed. Refused if the price has changed."""
    return _shop_trade(args, playermoniker, item, count, "buy", confirmed_unit, pool=pool)


def sell_item(args, playermoniker: str, item: str, count: int, confirmed_unit: int, pool=None) -> dict:
    """The player sells ``count`` of ``item`` at the buy-back price they confirmed. Refused if the price has changed."""
    return _shop_trade(args, playermoniker, item, count, "sell", confirmed_unit, pool=pool)
