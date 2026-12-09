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

from bbsengine6 import bank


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
