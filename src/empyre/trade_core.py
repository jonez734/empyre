"""transact(): the one-transaction core shared by trade() and the Iron Works (handbook/todo/trade-03-core.md).

Moves stock and money for one buy or sell. It never prints and never commits: the caller owns the connection.

Semantics:
- ``stock`` is the adapter for the holding that changes. The core never infers a gain or a loss: the caller passes the
  signed change in that holding (``delta``), and the adapter applies it. A player's buy is +count to the player's items
  and -count to the shop's row; a player's sell is the reverse. The adapter's ``check(conn, delta)`` returns None when the
  holding can take the change, or the refusal message.
- The money moved is ``total - fee`` on both sides (the fee is withheld, as trade() does today).
- A buy debits ``moniker`` and, when ``counterparty`` is given, credits it. A sell debits ``counterparty`` and credits
  ``moniker``. With no counterparty only the player's side moves, which is trade()'s current behaviour.
- A refused money call sets the stock back and returns success False. A raising money call sets the stock back and
  re-raises. In both cases the caller's rollback also undoes the stock change.
"""

from __future__ import annotations

import json
from typing import Optional, Protocol

from bbsengine6 import bank


class ObjectResourceStock:
    """One player's in-memory resource as a stock adapter.

    Legacy menu trades operate on a loaded Player object and save it after the
    transaction. Shop services use :class:`PlayerResourceStock` below to lock
    and update the database row directly.
    """

    def __init__(self, player, item: str):
        self.player = player
        self.item = item

    def lock(self, conn):
        return None

    def check(self, conn, delta):
        have = int(getattr(self.player, self.item))
        if have + int(delta) < 0:
            return f"you only have {have} to sell"
        return None

    def apply(self, conn, delta):
        setattr(self.player, self.item, int(getattr(self.player, self.item)) + int(delta))


class PlayerResourceStock:
    """One player's JSONB resource as a trade stock adapter.

    The row is locked before checking or changing it. Updates preserve every
    other resource key and metadata on the player row.
    """

    def __init__(self, moniker: str, item: str, args=None):
        self.moniker = moniker
        self.item = item
        self.args = args
        self.resources = None
        self.value = 0

    def lock(self, conn):
        from bbsengine6 import database

        with database.cursor(conn) as cur:
            database.execute(cur, database.query(
                "select resources from empyre.__player where moniker = :moniker for update",
                moniker=self.moniker,
            ))
            row = cur.fetchone()
        if row is None:
            raise LookupError("no such player")
        raw = row["resources"] if isinstance(row, dict) else row[0]
        if isinstance(raw, str):
            raw = json.loads(raw)
        self.resources = dict(raw or {})
        entry = self.resources.get(self.item) or {}
        self.value = int(entry.get("value") or 0) if isinstance(entry, dict) else int(entry or 0)

    def check(self, conn, delta):
        if self.resources is None:
            raise RuntimeError("player resource must be locked before checking")
        if self.value + int(delta) < 0:
            return f"you only have {self.value} {self.item}"
        return None

    def apply(self, conn, delta):
        if self.resources is None:
            raise RuntimeError("player resource must be locked before changing")
        self.value += int(delta)
        raw_entry = self.resources.get(self.item)
        entry = dict(raw_entry) if isinstance(raw_entry, dict) else {}
        entry["value"] = self.value
        self.resources[self.item] = entry
        from bbsengine6 import database

        changed = database.update(
            self.args,
            "empyre.__player",
            self.moniker,
            {"resources": database.Jsonb(self.resources)},
            primarykey="moniker",
            conn=conn,
            commit=False,
            return_count=True,
            raise_on_error=True,
        )
        if changed != 1:
            raise LookupError("no such player")


class NoStock:
    """No-op stock adapter for a coin-only leg when a shared shop moves the item stock."""

    def lock(self, conn):
        return None

    def check(self, conn, delta):
        return None

    def apply(self, conn, delta):
        return None


class ShopPlayerStock(Protocol):
    """The locked player holding used while a Shop trade is in progress."""

    value: int

    def check(self, conn, delta) -> Optional[str]: ...

    def apply(self, conn, delta): ...


def sync_player_coins(conn, args, moniker: str) -> int:
    """Mirror the BankService balance into the legacy Player JSON resource, in the same transaction."""
    from bbsengine6 import database

    with database.cursor(conn) as cur:
        database.execute(cur, database.query(
            "select balance from bank.__account where moniker = :moniker for update",
            moniker=moniker,
        ))
        row = cur.fetchone()
    if row is None:
        raise LookupError(f"bank account {moniker} is missing")
    balance = int(row["balance"] if isinstance(row, dict) else row[0])
    coins = PlayerResourceStock(moniker, "coins", args=args)
    coins.lock(conn)
    coins.apply(conn, balance - coins.value)
    return balance


def transact_shop_trade(conn, args, *, shopmoniker: str, moniker: str, item: str, count: int,
                        direction: str, confirmed_unit: int, counterparty: str, fee_percent,
                        stock: ShopPlayerStock, price_resolver=None, shop_action=None) -> dict:
    """Join bbsengine6's shop-stock trade to Empyre's player stock and bank legs.

    The caller locks ``stock`` before invoking this function, resolves any
    game-specific Shop/Building consistency, and owns commit/rollback. The
    shared Shop API locks and moves its own stock; this function moves the
    player's resource on the same connection and runs the matching coin leg.
    """
    from bbsengine6.shop import trade as shop_trade

    if direction not in ("buy", "sell"):
        raise ValueError(f"direction must be buy or sell, not {direction!r}")

    delta = int(count) if direction == "buy" else -int(count)
    bank_failure = {}

    def coin_leg(total, leg_direction):
        refusal = stock.check(conn, delta)
        if refusal is not None:
            return {"success": False, "message": refusal}
        result = transact(
            conn,
            args,
            moniker=moniker,
            item=item,
            count=1,
            direction=leg_direction,
            price=total,
            fee_percent=fee_percent,
            counterparty=counterparty,
            stock=NoStock(),
            shopmoniker=shopmoniker,
        )
        if not result["success"]:
            bank_failure.update(result)
        return result

    action = shop_action
    if action is None:
        action = shop_trade.buy if direction == "buy" else shop_trade.sell
    try:
        result = action(
            conn,
            shopmoniker,
            item,
            count,
            confirmed_unit,
            coin_leg,
            price_resolver=price_resolver,
            args=args,
        )
    except shop_trade.TradeRefused as exc:
        if bank_failure.get("bank"):
            exc.bank = True
        raise

    stock.apply(conn, delta)
    balance_after = sync_player_coins(conn, args, moniker)
    return {
        "success": True,
        "message": result.get("message", f"{direction} complete"),
        "item": item,
        "direction": direction,
        "count": int(count),
        "holding": stock.value,
        "coins": balance_after,
        "unit": result["unit"],
        "total": result["total"],
    }


def fee_on(total: int, fee_percent) -> int:
    """The fee on ``total``, rounded down. Zero or a negative percentage charges nothing."""
    pct = float(fee_percent or 0)
    if pct <= 0:
        return 0
    return int(total * pct / 100)


def _move(args, moniker: str, amount: int, *, debit: bool, label: str, description: str,
          conn=None, shopmoniker=None) -> dict:
    """One bank leg. With ``conn`` the leg joins the caller's transaction; with ``shopmoniker`` the ledger row is tagged."""
    svc = bank.BankService(args)
    if debit:
        return svc.remove_funds(moniker, amount, transaction_type=label, description=description,
                                conn=conn, shopmoniker=shopmoniker)
    return svc.add_funds(moniker, amount, transaction_type=label, description=description,
                         conn=conn, shopmoniker=shopmoniker)


#: Ledger type of each leg when a shop produced the trade. Non-shop trades keep "purchase" / "sale".
_SHOP_LABELS = {
    "buy": {"player": "shop_purchase", "counterparty": "shop_sale"},
    "sell": {"player": "shop_buyback", "counterparty": "shop_buyback"},
}


def transact(conn, args, *, moniker: str, item: str, count: int, direction: str, price: int,
             fee_percent, counterparty, stock, coins=None, shopmoniker=None) -> dict:
    """Buy or sell ``count`` of ``item`` for ``moniker`` at ``price`` each. Returns {success, message, stock, coins}.

    ``stock`` is an adapter with ``lock(conn)``, ``check(conn, delta)`` (None, or the refusal message) and
    ``apply(conn, delta)``. ``delta`` is the signed change in the **player's** holding: ``+count`` on a buy, ``-count`` on
    a sell. An adapter whose own row moves the other way (the shop's stock) negates it inside ``check`` and ``apply``.

    ``coins`` is the player's coin count when the caller holds it; None reads the bank balance (the shops do).
    """
    if direction not in ("buy", "sell"):
        raise ValueError(f"direction must be buy or sell, not {direction!r}")
    count = int(count)
    if count < 1:
        return {"success": False, "message": "quantity must be at least one", "stock": None, "coins": None}

    stock.lock(conn)
    total = count * int(price)
    net = total - fee_on(total, fee_percent)
    bank_service = bank.BankService(args)
    if coins is None:
        coins = bank_service.get_balance(moniker)

    # The delta is the change in the player's holding. The stock adapter decides what it means for its own row
    # (a shop's row moves the opposite way to the player's items).
    if direction == "buy":
        if coins < net:
            return {"success": False, "message": f"you need {net - coins} more coins", "stock": None, "coins": coins}
        delta = count
    else:
        delta = -count

    refusal = stock.check(conn, delta)
    if refusal is not None:
        return {"success": False, "message": refusal, "stock": None, "coins": coins}

    stock.apply(conn, delta)
    labels = _SHOP_LABELS[direction] if shopmoniker else {"player": "purchase" if direction == "buy" else "sale",
                                                          "counterparty": "sale" if direction == "buy" else "purchase"}
    try:
        if direction == "buy":
            steps = [(moniker, net, True, labels["player"])]
            if counterparty:
                steps.append((counterparty, net, False, labels["counterparty"]))
        else:
            steps = [(moniker, net, False, labels["player"])]
            if counterparty:
                steps.insert(0, (counterparty, net, True, labels["counterparty"]))
        for who, amount, debit, label in steps:
            result = _move(args, who, amount, debit=debit, label=label,
                           description=f"{direction} {count} {item}",
                           conn=conn if shopmoniker else None, shopmoniker=shopmoniker)
            if not result or result.get("success", False) is not True:
                stock.apply(conn, -delta)
                return {"success": False, "message": (result or {}).get("message", "unknown error"),
                        "stock": None, "coins": coins, "bank": True}
    except Exception:
        stock.apply(conn, -delta)
        raise

    return {"success": True, "message": "ok", "stock": None, "coins": bank_service.get_balance(moniker)}
