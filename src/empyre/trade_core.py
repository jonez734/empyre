"""transact(): the one-transaction core shared by trade() and the Iron Works (handbook/todo/trade-03-core.md).

Moves stock and money for one buy or sell. It never prints and never commits: the caller owns the connection.

Semantics:
- ``stock`` is the adapter for the holding that changes: a buy adds to it, a sell takes from it.
- The money moved is ``total - fee`` on both sides (the fee is withheld, as trade() does today).
- A buy debits ``moniker`` and, when ``counterparty`` is given, credits it. A sell debits ``counterparty`` and credits
  ``moniker``. With no counterparty only the player's side moves, which is trade()'s current behaviour.
- A refused money call sets the stock back and returns success False. A raising money call sets the stock back and
  re-raises. In both cases the caller's rollback also undoes the stock change.
"""

from __future__ import annotations

from bbsengine6 import bank


def fee_on(total: int, fee_percent) -> int:
    """The fee on ``total``, rounded down. Zero or a negative percentage charges nothing."""
    pct = float(fee_percent or 0)
    if pct <= 0:
        return 0
    return int(total * pct / 100)


def _move(args, moniker: str, amount: int, *, debit: bool, label: str, description: str) -> dict:
    svc = bank.BankService(args)
    if debit:
        return svc.remove_funds(moniker, amount, transaction_type=label, description=description)
    return svc.add_funds(moniker, amount, transaction_type=label, description=description)


def transact(conn, args, *, moniker: str, item: str, count: int, direction: str, price: int,
             fee_percent, counterparty, stock, coins=None) -> dict:
    """Buy or sell ``count`` of ``item`` for ``moniker`` at ``price`` each. Returns {success, message, stock, coins}.

    ``coins`` is the player's coin count when the caller holds it (trade() does, on the player object). When it is None
    the bank balance is read instead (the shops do).
    """
    if direction not in ("buy", "sell"):
        raise ValueError(f"direction must be buy or sell, not {direction!r}")
    count = int(count)
    if count < 1:
        return {"success": False, "message": "quantity must be at least one", "stock": None, "coins": None}

    stock.lock(conn)
    have = int(stock.get(conn))
    total = count * int(price)
    net = total - fee_on(total, fee_percent)
    bank_service = bank.BankService(args)
    if coins is None:
        coins = bank_service.get_balance(moniker)

    if direction == "buy":
        if coins < net:
            return {"success": False, "message": f"you need {net - coins} more coins",
                    "stock": have, "coins": coins}
        new_stock = have + count
    else:
        if count > have:
            return {"success": False, "message": f"you only have {have} to sell",
                    "stock": have, "coins": coins}
        new_stock = have - count

    stock.set(conn, new_stock)
    try:
        if direction == "buy":
            steps = [(moniker, net, True, "purchase"), ]
            if counterparty:
                steps.append((counterparty, net, False, "sale"))
        else:
            steps = [(moniker, net, False, "sale"), ]
            if counterparty:
                steps.insert(0, (counterparty, net, True, "purchase"))
        for who, amount, debit, label in steps:
            result = _move(args, who, amount, debit=debit, label=label,
                           description=f"{direction} {count} {item}")
            if not result or result.get("success", False) is not True:
                stock.set(conn, have)
                return {"success": False, "message": (result or {}).get("message", "unknown error"),
                        "stock": have, "coins": coins, "bank": True}
    except Exception:
        stock.set(conn, have)
        raise

    return {"success": True, "message": "ok", "stock": new_stock,
            "coins": bank_service.get_balance(moniker)}
