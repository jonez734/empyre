"""The sawmill's production step (handbook/todo/sawmill.md, step 7): one run buys the recipe's logs from the market with the
sawmill's own account, and adds its lumber to the market's storage. One transaction on one connection.

The purchase is trade_core.transact: the sawmill is the buyer, the market is the counterparty, and the market's timber row is
the stock adapter. The lumber is added under the same lock. Any refusal rolls the whole run back, so nothing changes.
"""

from bbsengine6 import bank, database
from bbsengine6.shop import stock as shop_stock

from . import buildings, trade_core
from . import player as _player
from .market.seed import MARKET, MARKET_ACCOUNT


class _MarketStock:
    """One item's row in the market's storage, as the stock adapter trade_core.transact expects. The market holds the
    item, so a buy by the sawmill (delta > 0) takes stock out. The generic shop stock module does the work."""

    def __init__(self, item: str):
        self.item = item

    def lock(self, conn):
        try:
            shop_stock.lock(conn, MARKET, self.item)
        except LookupError:
            raise LookupError(f"the market has no {self.item} stock row")

    def check(self, conn, delta):
        return shop_stock.check(conn, MARKET, self.item, delta)

    def apply(self, conn, delta):
        shop_stock.apply(conn, MARKET, self.item, delta)


def _market_price(item: str) -> int:
    """The market's fixed price for an item, from RESOURCES (one source with the shop seed)."""
    return int(_player.RESOURCES[item]["price"])


def produce(args, building: str, pool=None, config=None) -> dict:
    """Run one batch of the sawmill's recipe: buy the inputs from the market, add the outputs to the market's storage.

    Refused, with nothing changed, when the market has too little of an input, the building's account cannot pay, or the
    market has no row for an output. Returns {success, message}.
    """
    recipe = buildings.recipe("sawmill", config)
    total_cost = 0
    try:
        with database.connect(args, pool=pool) as conn:
            for item, count in recipe["input"].items():
                price = _market_price(item)
                result = trade_core.transact(
                    conn, args, moniker=building, item=item, count=int(count), direction="buy", price=price,
                    fee_percent=0, counterparty=MARKET_ACCOUNT, stock=_MarketStock(item), shopmoniker=MARKET,
                )
                if not result.get("success"):
                    conn.rollback()
                    return {"success": False, "message": result.get("message", "purchase refused")}
                total_cost += int(count) * price
            for item, count in recipe["output"].items():
                try:
                    shop_stock.lock(conn, MARKET, item)
                except LookupError:
                    conn.rollback()
                    return {"success": False, "message": f"the market has no {item} row"}
                shop_stock.apply(conn, MARKET, item, -int(count))
            conn.commit()
    except Exception as e:
        return {"success": False, "message": str(e).splitlines()[0]}
    return {"success": True, "message": f"produced {recipe['output']} for {total_cost} coins", "cost": total_cost}


def sysop_batch(args, building: str, sysop: bool, pool=None, config=None) -> dict:
    """Run one batch of the sawmill's recipe: a sysop action, the only menu entry for production in this stage.

    A non-sysop is refused before anything is read or written. There is no turn process yet; see handbook/todo/sawmill.md.
    """
    if sysop is not True:
        return {"success": False, "message": "only a sysop may run a sawmill batch"}
    return produce(args, building, pool=pool, config=config)
