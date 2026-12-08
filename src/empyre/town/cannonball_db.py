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


def _stock_row(args, item: str, pool=None):
    """(count) for an item, or None when the item has no stock row."""
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select count from empyre.__shop_storage where shopmoniker = %s and itemmoniker = %s", (SHOP, item))
            row = cur.fetchone()
    return None if row is None else int(row["count"])


def _sell_stock(args, item: str, count: int, pool=None) -> dict:
    """Check the stock covers ``count`` and deplete it, in one locked update. Refused when sold out."""
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select count from empyre.__shop_storage where shopmoniker = %s and itemmoniker = %s for update", (SHOP, item))
            row = cur.fetchone()
            if row is None:
                return {"success": False, "message": f"the Iron Works has no {item}"}
            if not cannonballs.can_sell(int(row["count"]), count):
                return {"success": False, "message": f"the Iron Works has only {row['count']} {item} left"}
            cur.execute("update empyre.__shop_storage set count = %s, dateupdated = now() where shopmoniker = %s and itemmoniker = %s",
                        (cannonballs.deplete(int(row["count"]), count), SHOP, item))
        conn.commit()
    return {"success": True}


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


def _take_and_credit(svc, playermoniker: str, total: int, reason: str, label: str) -> dict:
    """Debit the player and credit the Iron Works account. Refused when the shop account does not exist, before any coin
    moves. If the credit is refused after the debit, the debit is reversed, so the player keeps the coins."""
    if not svc.account.get(SHOP_ACCOUNT):
        return {"success": False, "message": "the Iron Works is closed: its account does not exist yet"}
    charged = svc.remove_funds(playermoniker, total, transaction_type=f"{label}_purchase", description=reason)
    if not charged or charged.get("success") is False:
        return {"success": False, "message": (charged or {}).get("message", "the bank refused the charge")}
    credited = svc.add_funds(SHOP_ACCOUNT, total, transaction_type=f"{label}_sale", description=reason)
    if not credited or credited.get("success") is False:
        svc.add_funds(playermoniker, total, transaction_type=f"{label}_refund", description=reason)
        return {"success": False, "message": (credited or {}).get("message", "the Iron Works could not take the coins")}
    return {"success": True}


def buy_balls(args, playermoniker: str, count: int, price: int, pool=None) -> dict:
    """Charge ``count * price`` coins and add ``count`` balls to the player's stock. Refused when the coins are short."""
    try:
        total = cannonballs.cost(count, price)
    except (TypeError, ValueError):
        return {"success": False, "message": "bad count or price"}
    svc = bank.BankService(args)
    if not cannonballs.can_afford(svc.get_balance(playermoniker), total):
        return {"success": False, "message": f"you need {total} coins for {count} cannonballs"}

    stocked = _sell_stock(args, "cannonballs", count, pool=pool)
    if stocked["success"] is False:
        return stocked
    paid = _take_and_credit(svc, playermoniker, total, f"cannonballs x{count}", "cannonball")
    if paid["success"] is False:
        return paid

    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s for update", (playermoniker,))
            row = cur.fetchone()
            res = dict(row["resources"] or {})
            have = int((res.get("cannonballs") or {}).get("value") or 0)
            res["cannonballs"] = {"value": cannonballs.buy(count, have)}
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps(res), playermoniker))
        conn.commit()
    return {"success": True, "message": f"bought {count} cannonballs for {total} coins"}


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


def buy_cannons(args, playermoniker: str, count: int, price: int, pool=None) -> dict:
    """Charge ``count * price`` coins and add ``count`` cannons to the player's stock. Refused when the coins are short.

    Same order as buy_balls: the bank charge comes first, and only an accepted charge changes the stock.
    """
    try:
        total = cannonballs.cost(count, price)
    except (TypeError, ValueError):
        return {"success": False, "message": "bad count or price"}
    svc = bank.BankService(args)
    if not cannonballs.can_afford(svc.get_balance(playermoniker), total):
        return {"success": False, "message": f"you need {total} coins for {count} cannons"}

    stocked = _sell_stock(args, "cannons", count, pool=pool)
    if stocked["success"] is False:
        return stocked
    paid = _take_and_credit(svc, playermoniker, total, f"cannons x{count}", "cannon")
    if paid["success"] is False:
        return paid

    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s for update", (playermoniker,))
            row = cur.fetchone()
            res = dict(row["resources"] or {})
            have = int((res.get("cannons") or {}).get("value") or 0)
            res["cannons"] = {"value": cannonballs.buy_cannons(count, have)}
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps(res), playermoniker))
        conn.commit()
    return {"success": True, "message": f"bought {count} cannons for {total} coins"}


RESTOCK_ITEMS = {"cannons": "cannons", "cannonballs": "cannonballs"}


def sell_to_ironworks(args, playermoniker: str, item: str, count: int, price: int, pool=None) -> dict:
    """The Iron Works buys ``count`` of ``item`` from a player at ``price`` each (below retail).

    Refused, with nothing changed, when the player does not hold ``count``, or the shop's account cannot pay the total.
    Otherwise ironworks_bank pays the player, and the player's stock and the Iron Works stock move by ``count``.
    """
    if item not in RESTOCK_ITEMS:
        return {"success": False, "message": f"the Iron Works does not buy {item}"}
    try:
        total = cannonballs.buy_cost(count, price)
    except (TypeError, ValueError):
        return {"success": False, "message": "bad count or price"}
    if int(count) < 1:
        return {"success": False, "message": "sell at least one"}

    svc = bank.BankService(args)
    if not svc.account.get(SHOP_ACCOUNT):
        return {"success": False, "message": "the Iron Works is closed: its account does not exist yet"}
    if not cannonballs.can_buy_from_player(svc.get_balance(SHOP_ACCOUNT), total):
        return {"success": False, "message": "the Iron Works cannot afford that many right now"}

    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s for update", (playermoniker,))
            prow = cur.fetchone()
            if prow is None:
                return {"success": False, "message": "no such player"}
            pres = dict(prow["resources"] or {})
            have = int((pres.get(item) or {}).get("value") or 0)
            if have < int(count):
                return {"success": False, "message": f"you only have {have} {item}"}
            cur.execute("select count from empyre.__shop_storage where shopmoniker = %s and itemmoniker = %s for update", (SHOP, item))
            srow = cur.fetchone()
            if srow is None:
                return {"success": False, "message": f"the Iron Works has no {item} row"}
            paid = svc.remove_funds(SHOP_ACCOUNT, total, transaction_type=f"{item}_buyback",
                                    description=f"bought {count} {item} from {playermoniker}")
            if not paid or paid.get("success") is False:
                return {"success": False, "message": (paid or {}).get("message", "the Iron Works could not pay")}
            received = svc.add_funds(playermoniker, total, transaction_type=f"{item}_sold_to_ironworks",
                                     description=f"sold {count} {item} to the Iron Works")
            if not received or received.get("success") is False:
                svc.add_funds(SHOP_ACCOUNT, total, transaction_type=f"{item}_buyback_refund",
                              description=f"refund: sale of {count} {item}")
                return {"success": False, "message": (received or {}).get("message", "the sale could not be paid")}
            pres[item] = {"value": have - int(count)}
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps(pres), playermoniker))
            cur.execute("update empyre.__shop_storage set count = %s, dateupdated = now() where shopmoniker = %s and itemmoniker = %s",
                        (cannonballs.add_stock(int(srow["count"]), count), SHOP, item))
        conn.commit()
    return {"success": True, "message": f"sold {count} {item} to the Iron Works for {total} coins"}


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


def buy_item(args, playermoniker: str, item: str, count: int, pool=None) -> dict:
    """The player buys ``count`` of ``item`` at the item's sale price. Stock, then coins, then the player's stock."""
    row = _item_row(args, item, pool=pool)
    if row is None:
        return {"success": False, "message": f"the Iron Works does not sell {item}"}
    if int(count) < 1:
        return {"success": False, "message": "buy at least one"}
    total = cannonballs.cost(count, row["price"])
    svc = bank.BankService(args)
    if not cannonballs.can_afford(svc.get_balance(playermoniker), total):
        return {"success": False, "message": f"you need {total} coins for {count} {item}"}
    stocked = _sell_stock(args, item, count, pool=pool)
    if stocked["success"] is False:
        return stocked
    paid = _take_and_credit(svc, playermoniker, total, f"{item} x{count}", item)
    if paid["success"] is False:
        return paid
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s for update", (playermoniker,))
            res = dict(cur.fetchone()["resources"] or {})
            have = int((res.get(item) or {}).get("value") or 0)
            res[item] = {"value": have + int(count)}
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps(res), playermoniker))
        conn.commit()
    return {"success": True, "message": f"bought {count} {item} for {total} coins"}


def sell_item(args, playermoniker: str, item: str, count: int, pool=None) -> dict:
    """The player sells ``count`` of ``item`` to the shop at the item's buy price. Refused when the player lacks them."""
    row = _item_row(args, item, pool=pool)
    if row is None:
        return {"success": False, "message": f"the Iron Works does not buy {item}"}
    if int(count) < 1:
        return {"success": False, "message": "sell at least one"}
    total = cannonballs.buy_cost(count, row["buyprice"])
    svc = bank.BankService(args)
    if not svc.account.get(SHOP_ACCOUNT):
        return {"success": False, "message": "the Iron Works is closed: its account does not exist yet"}
    if not cannonballs.can_buy_from_player(svc.get_balance(SHOP_ACCOUNT), total):
        return {"success": False, "message": "the Iron Works cannot afford that many right now"}
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s for update", (playermoniker,))
            prow = cur.fetchone()
            if prow is None:
                return {"success": False, "message": "no such player"}
            pres = dict(prow["resources"] or {})
            have = int((pres.get(item) or {}).get("value") or 0)
            if have < int(count):
                return {"success": False, "message": f"you only have {have} {item}"}
            cur.execute("select count from empyre.__shop_storage where shopmoniker = %s and itemmoniker = %s for update",
                        (SHOP, item))
            srow = cur.fetchone()
            if srow is None:
                return {"success": False, "message": f"the Iron Works has no {item} stock row"}
            paid = svc.remove_funds(SHOP_ACCOUNT, total, transaction_type=f"{item}_buyback",
                                    description=f"bought {count} {item} from {playermoniker}")
            if not paid or paid.get("success") is False:
                return {"success": False, "message": (paid or {}).get("message", "the Iron Works could not pay")}
            received = svc.add_funds(playermoniker, total, transaction_type=f"{item}_sold_to_ironworks",
                                     description=f"sold {count} {item} to the Iron Works")
            if not received or received.get("success") is False:
                svc.add_funds(SHOP_ACCOUNT, total, transaction_type=f"{item}_buyback_refund",
                              description=f"refund: sale of {count} {item}")
                return {"success": False, "message": (received or {}).get("message", "the sale could not be paid")}
            pres[item] = {"value": have - int(count)}
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps(pres), playermoniker))
            cur.execute("update empyre.__shop_storage set count = %s, dateupdated = now() "
                        "where shopmoniker = %s and itemmoniker = %s",
                        (cannonballs.add_stock(int(srow["count"]), count), SHOP, item))
        conn.commit()
    return {"success": True, "message": f"sold {count} {item} to the Iron Works for {total} coins"}


def restock_item(args, item: str, count: int, sysop: bool, pool=None) -> dict:
    """A sysop adds ``count`` of ``item`` to the shop's stock. Takes no coins. Refused for anyone else."""
    if _item_row(args, item, pool=pool) is None:
        return {"success": False, "message": f"the Iron Works does not sell {item}"}
    return restock(args, item, count, sysop=sysop, pool=pool)
