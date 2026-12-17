"""UI-neutral Iron Works service API.

Terminal, Tk, GTK, and other front ends call this module for catalog, quote,
inventory, ownership, restock, and buy/sell operations. It contains no prompts
or terminal output. Building identity/account comes from Empyre's Building API;
prices and stock come from bbsengine6 Shop; coin movement comes from
BankService through Empyre's transaction core.
"""

from __future__ import annotations

from bbsengine6 import bank, database
from bbsengine6.shop import ledger as shop_ledger
from bbsengine6.shop import restock as shop_restock
from bbsengine6.shop import trade as shop_trade

from ... import building as building_service
from ... import trade_core
from . import seed as ironworks_seed

SHOP = "ironworks"


# ---- pure item and fort rules -------------------------------------------------

def cost(count: int, price: int) -> int:
    return int(count) * int(price)


def can_afford(coins: int, cost: int) -> bool:
    return int(coins) >= int(cost)


def add_player_stock(count: int, have: int) -> int:
    if int(count) < 1:
        raise ValueError("buy at least one")
    return int(have) + int(count)


def install(player_balls: int, fort_balls: int, amount: int, cap: int) -> tuple[int, int]:
    """Move cannonballs from a player into a fort, respecting player stock and fort capacity."""
    if int(amount) < 1:
        raise ValueError("install at least one cannonball")
    if int(amount) > int(player_balls):
        raise ValueError("you do not have that many cannonballs")
    moved = min(int(amount), max(int(cap) - int(fort_balls), 0))
    return int(player_balls) - moved, int(fort_balls) + moved


def can_sell(stock: int, count: int) -> bool:
    return int(count) <= int(stock)


def deplete(stock: int, count: int) -> int:
    if int(count) > int(stock):
        raise ValueError("not enough stock")
    return int(stock) - int(count)


def restock_count(stock: int, count: int, sysop: bool) -> int:
    if sysop is not True:
        raise PermissionError("only a sysop may restock the Iron Works")
    if int(count) < 1:
        raise ValueError("restock at least one")
    return int(stock) + int(count)


def buy_cost(count: int, price: int) -> int:
    return int(count) * int(price)


def can_buy_from_player(shop_coins: int, cost: int) -> bool:
    return int(shop_coins) >= int(cost)


def add_stock(stock: int, count: int) -> int:
    if int(count) < 1:
        raise ValueError("buy at least one")
    return int(stock) + int(count)


def _row_dict(row, columns: tuple[str, ...]) -> dict:
    if isinstance(row, dict):
        return row
    return dict(zip(columns, row))


# ---- read API -----------------------------------------------------------------

def catalog(args, pool=None) -> list[dict]:
    """Return open Shop items with their prices; suitable for any UI to render."""
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            database.execute(cur, database.query(
                "select moniker, price, buyprice, modulepath from shop.__shop_item "
                "where status = 'open' order by moniker"
            ))
            return [_row_dict(row, ("moniker", "price", "buyprice", "modulepath"))
                    for row in cur.fetchall()]


def item_row(args, item: str, pool=None):
    """Return one open Shop item row, or None when the Shop does not list it."""
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            database.execute(cur, database.query(
                "select moniker, price, buyprice from shop.__shop_item "
                "where moniker = :item and status = 'open'",
                item=item,
            ))
            return cur.fetchone()


def quote(args, item: str, direction: str, count: int = 1, pool=None) -> dict:
    """Return a confirmed unit/total quote from the shared item row."""
    if direction not in ("buy", "sell"):
        return {"success": False, "code": "invalid_direction", "message": "invalid trade direction"}
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        return {"success": False, "code": "invalid_count", "message": "at least one"}
    row = item_row(args, item, pool=pool)
    if row is None:
        return {"success": False, "code": "item_unavailable", "message": f"the Iron Works does not list {item}"}
    row = _row_dict(row, ("moniker", "price", "buyprice"))
    unit = row["price" if direction == "buy" else "buyprice"]
    if unit is None:
        return {"success": False, "code": "no_price", "message": f"{item} has no {direction} price"}
    return {"success": True, "item": item, "direction": direction, "count": int(count),
            "unit": int(unit), "total": int(count) * int(unit)}


def inventory(args, pool=None) -> list[dict]:
    """Return item counts and the current Shop prices as data, without rendering."""
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            database.execute(cur, database.query(
                "select s.itemmoniker, s.count, i.price, i.buyprice "
                "from shop.__shop_storage s join shop.__shop_item i on i.moniker = s.itemmoniker "
                "where s.shopmoniker = :shop order by s.itemmoniker",
                shop=SHOP,
            ))
            return [_row_dict(row, ("itemmoniker", "count", "price", "buyprice"))
                    for row in cur.fetchall()]


def owner(args, pool=None):
    """Return the canonical Building owner for the Iron Works."""
    with database.connect(args, pool=pool) as conn:
        record = building_service.get(conn, SHOP)
    return None if record is None else record["ownermoniker"]


def bank_account(args, pool=None) -> str | None:
    """Return the canonical Building bank-account moniker after checking its Shop mirror."""
    with database.connect(args, pool=pool) as conn:
        error = building_service.shop_consistency_error(conn, SHOP)
        if error is not None:
            return None
        return building_service.bank_account(conn, SHOP)


def balance(args, pool=None) -> int | None:
    account = bank_account(args, pool=pool)
    return bank.BankService(args).get_balance(account) if account else None


def ledger(args, limit: int = 50, pool=None) -> list[dict]:
    with database.connect(args, pool=pool) as conn:
        error = building_service.shop_consistency_error(conn, SHOP)
        if error is not None:
            return []
        return shop_ledger.entries(conn, SHOP, limit=limit)


# ---- transaction and management API ------------------------------------------

def _refusal(err) -> dict:
    result = {"success": False, "message": str(err)}
    if getattr(err, "price_changed", False):
        result.update(code="price_changed", price_changed=True, unit=err.unit)
    return result


def _trade(args, player_moniker: str, item: str, count: int, direction: str, confirmed_unit: int,
           pool=None, player=None) -> dict:
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        return {"success": False, "code": "invalid_count", "message": "at least one"}
    action = shop_trade.buy if direction == "buy" else shop_trade.sell
    with database.connect(args, pool=pool) as conn:
        items = trade_core.PlayerResourceStock(player_moniker, item, args=args)
        coin_failure = {}
        try:
            items.lock(conn)
            consistency = building_service.shop_consistency_error(conn, SHOP)
            if consistency is not None:
                raise LookupError(consistency)
            counterparty = building_service.bank_account(conn, SHOP)
            fee_percent = ironworks_seed.fee_percent()

            def coin_leg(total, leg_direction):
                delta = int(count) if leg_direction == "buy" else -int(count)
                refusal = items.check(conn, delta)
                if refusal is not None:
                    return {"success": False, "message": refusal}
                result = trade_core.transact(
                    conn,
                    args,
                    moniker=player_moniker,
                    item=item,
                    count=1,
                    direction=leg_direction,
                    price=total,
                    fee_percent=fee_percent,
                    counterparty=counterparty,
                    stock=trade_core.NoStock(),
                    shopmoniker=SHOP,
                )
                if not result["success"]:
                    coin_failure.update(result)
                return result

            result = action(conn, SHOP, item, count, confirmed_unit, coin_leg, args=args)
            items.apply(conn, int(count) if direction == "buy" else -int(count))
            balance_after = trade_core.sync_player_coins(conn, args, player_moniker)
            conn.commit()
            if player is not None:
                player.setresourcevalue(item, items.value, allow_new=True)
                player.setresourcevalue("coins", balance_after)
            return {"success": True, "message": result.get("message", f"{direction} complete"),
                    "item": item, "direction": direction, "count": int(count),
                    "holding": items.value, "coins": balance_after, "unit": result["unit"],
                    "total": result["total"]}
        except shop_trade.TradeRefused as exc:
            conn.rollback()
            refusal = _refusal(exc)
            refusal["holding"] = items.value
            if coin_failure.get("bank"):
                refusal["code"] = "bank_refused"
            return refusal
        except LookupError as exc:
            conn.rollback()
            return {"success": False, "code": "missing_record", "message": str(exc)}
        except Exception:
            conn.rollback()
            raise


def buy(args, player_moniker: str, item: str, count: int, confirmed_unit: int, pool=None, player=None) -> dict:
    return _trade(args, player_moniker, item, count, "buy", confirmed_unit, pool=pool, player=player)


def sell(args, player_moniker: str, item: str, count: int, confirmed_unit: int, pool=None, player=None) -> dict:
    return _trade(args, player_moniker, item, count, "sell", confirmed_unit, pool=pool, player=player)


def restock(args, item: str, count: int, *, sysop: bool, pool=None) -> dict:
    with database.connect(args, pool=pool) as conn:
        result = shop_restock.add(conn, SHOP, item, count, sysop=sysop, args=args)
        if result.get("success"):
            conn.commit()
        else:
            conn.rollback()
        return result


def set_owner(args, member_moniker: str, *, sysop: bool, pool=None) -> dict:
    with database.connect(args, pool=pool) as conn:
        result = building_service.set_owner(args, conn, SHOP, member_moniker, sysop=sysop)
        if result.get("success"):
            conn.commit()
        else:
            conn.rollback()
        return result


def clear_owner(args, *, sysop: bool, pool=None) -> dict:
    with database.connect(args, pool=pool) as conn:
        result = building_service.clear_owner(args, conn, SHOP, sysop=sysop)
        if result.get("success"):
            conn.commit()
        else:
            conn.rollback()
        return result
