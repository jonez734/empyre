"""Market trades through the shared shop stock and bank transaction APIs.

Market item prices remain holding-scaled. Land is a special unstocked market
trade, so it uses the same bank core without a shop item/storage row.
"""

from bbsengine6 import database
from bbsengine6.shop import trade as shop_trade

from .. import building as building_service
from .. import trade_config, trade_core
from .seed import ITEMS, MARKET


def _fee_percent(args) -> float:
    configured = trade_config.fee_percent()
    if configured is not None:
        return configured
    return getattr(args, "trade_fee", 0) or 0


def _price(base_price: int, divisor: int, holding: int) -> int:
    return int(base_price) + int(holding) // int(divisor)


def _failure(exc) -> dict:
    result = {"success": False, "message": str(exc)}
    if getattr(exc, "price_changed", False):
        result.update(price_changed=True, unit=exc.unit)
    return result


def transact(args, player, item: str, count: int, direction: str, confirmed_unit: int,
             *, base_price: int, divisor: int, pool=None) -> dict:
    """Trade one market resource and its coins atomically.

    Stocked resources use bbsengine6's shop.trade price-confirmation and stock
    locking. The player's JSONB resource and the bank legs use the same
    connection. Land has no shop item row, and is exchanged without shop stock.
    """
    if direction not in ("buy", "sell"):
        return {"success": False, "message": f"invalid trade direction: {direction}"}
    if int(count) < 1:
        return {"success": False, "message": "quantity must be at least one"}
    if item not in ITEMS and item != "land":
        return {"success": False, "message": f"the market does not trade {item}"}

    with database.connect(args, pool=pool) as conn:
        stock = trade_core.PlayerResourceStock(player.moniker, item, args=args)
        coin_failure = {}
        try:
            # Keep lock order consistent with Iron Works: player item, then shop item stock.
            stock.lock(conn)
            consistency = building_service.shop_consistency_error(conn, MARKET)
            if consistency is not None:
                raise LookupError(consistency)
            counterparty = building_service.bank_account(conn, MARKET)
            fee_percent = _fee_percent(args)
            delta = int(count) if direction == "buy" else -int(count)

            if item == "land":
                unit = _price(base_price, divisor, stock.value)
                if unit != int(confirmed_unit):
                    conn.rollback()
                    return {
                        "success": False,
                        "message": f"the price changed to {unit} each; confirm again",
                        "price_changed": True,
                        "unit": unit,
                        "holding": stock.value,
                    }
                result = trade_core.transact(
                    conn,
                    args,
                    moniker=player.moniker,
                    item=item,
                    count=count,
                    direction=direction,
                    price=unit,
                    fee_percent=fee_percent,
                    counterparty=counterparty,
                    stock=stock,
                    shopmoniker=MARKET,
                )
                if not result["success"]:
                    conn.rollback()
                    result["holding"] = stock.value
                    return result
                trade_core.sync_player_coins(conn, args, player.moniker)
            else:
                def price_resolver(_conn, _shop, _item, _direction):
                    return _price(base_price, divisor, stock.value)

                def coin_leg(total, leg_direction):
                    refusal = stock.check(conn, delta)
                    if refusal is not None:
                        return {"success": False, "message": refusal}
                    result = trade_core.transact(
                        conn,
                        args,
                        moniker=player.moniker,
                        item=item,
                        count=1,
                        direction=leg_direction,
                        price=total,
                        fee_percent=fee_percent,
                        counterparty=counterparty,
                        stock=trade_core.NoStock(),
                        shopmoniker=MARKET,
                    )
                    if not result["success"]:
                        coin_failure.update(result)
                    return result

                trade = shop_trade.buy if direction == "buy" else shop_trade.sell
                trade(
                    conn,
                    MARKET,
                    item,
                    count,
                    confirmed_unit,
                    coin_leg,
                    price_resolver=price_resolver,
                    args=args,
                )
                stock.apply(conn, delta)
                trade_core.sync_player_coins(conn, args, player.moniker)

            conn.commit()
            return {"success": True, "message": f"{direction} {count} {item}", "holding": stock.value}
        except shop_trade.TradeRefused as exc:
            conn.rollback()
            result = _failure(exc)
            result["holding"] = stock.value
            if coin_failure.get("bank"):
                result["bank"] = True
            return result
        except LookupError as exc:
            conn.rollback()
            return {"success": False, "message": str(exc)}
        except Exception:
            conn.rollback()
            raise
