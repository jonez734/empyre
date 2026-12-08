"""Lock and commit an island attack (handbook/todo/island-attack.md).

Same discipline as combat/offline.py: lock the rows in a fixed order, resolve with the pure rules, write every change on
the one connection, commit once. Any error rolls the whole attack back.

Lock order: the attacker's player row, then the island owner's player row, then the island row, then its forts. Taking
the rows in one order means two attacks cannot deadlock. A lock that cannot be taken within combat.lock_wait_seconds
returns "busy": nothing is written and the attacker keeps the turn.
"""

import json

import psycopg

from bbsengine6 import database

from . import island_attack
from ..fort.lib import fort_resource
from .offline import LockBusy, lock_wait_seconds


def _set_lock_timeout(cur, wait_seconds: int) -> None:
    cur.execute(f"set local lock_timeout = '{int(wait_seconds)}s'")


def _lock_island(cur, islandmoniker: str):
    """Lock the island row and its forts; return (island_row, fort_rows). Raises LockBusy on a lock timeout."""
    cur.execute("select moniker, playermoniker, resources from empyre.__island where moniker = %s for update", (islandmoniker,))
    island = cur.fetchone()
    if island is None:
        raise LookupError(f"no island {islandmoniker!r}")
    cur.execute(
        "select moniker, resources from empyre.__fort where islandmoniker = %s order by moniker for update",
        (islandmoniker,),
    )
    forts = [{"moniker": r["moniker"], "resources": r["resources"]} for r in cur.fetchall()]
    return island, forts


def _lock_player(cur, moniker: str):
    cur.execute("select moniker, resources from empyre.__player where moniker = %s for update", (moniker,))
    row = cur.fetchone()
    if row is None:
        raise LookupError(f"no player {moniker!r}")
    return row


def _stock_of(resources) -> dict:
    res = resources or {}
    return {k: int(((res.get(k) or {}).get("value")) or 0) for k in island_attack.LOOT_KEYS}


def _with_value(resources, name: str, value: int) -> dict:
    out = dict(resources or {})
    out[name] = {"value": int(value)}
    return out


def _soldiers_of(resources) -> int:
    return int((((resources or {}).get("soldiers")) or {}).get("value") or 0)


def _write_news(cur, attacker: str, owner: str, island: str, result: dict) -> None:
    if result["winner"] == "attacker":
        text = f"{attacker} took {island} from {owner}: {result['forts_destroyed']} fort(s) destroyed."
    else:
        text = f"{owner}'s {island} held against {attacker}."
    cur.execute(
        "insert into empyre.__newsentry (message, status, datecreated, playermoniker) values (%s, %s, now(), %s)",
        (text, "attack", owner),
    )


def _apply(cur, attacker_row, owner_row, island_row, forts, result: dict, islandmoniker: str):
    """Write the attack's result to the locked rows. Runs on the attack's connection; nothing is committed here."""
    a_res = attacker_row["resources"]
    o_res = owner_row["resources"]
    i_res = island_row["resources"]

    if result["winner"] == "attacker":
        # The loot is the destroyed forts' own stock. It is written to the attacker; the forts are removed with it.
        for name in island_attack.LOOT_KEYS:
            taken = result["loot"][name]
            if taken:
                a_res = _with_value(a_res, name, _stock_of(a_res)[name] + taken)
        destroyed = result["forts_destroyed"]
        for fort in forts[:destroyed]:
            cur.execute("delete from empyre.__fort where moniker = %s", (fort["moniker"],))
    else:
        for name, lost in result["attacker_stock_lost"].items():
            if lost:
                a_res = _with_value(a_res, name, _stock_of(a_res)[name] - lost)

    a_res = _with_value(a_res, "soldiers", max(0, _soldiers_of(a_res) - result["soldiers_lost"]))

    # Cannonballs spent in the fight leave the forts that still stand (handbook/todo/cannon-spending.md). Cannons are
    # unchanged; the destroyed forts were removed above.
    for fort in result.get("forts_after") or []:
        cur.execute(
            "update empyre.__fort set resources = jsonb_set(coalesce(resources, '{}'::jsonb), '{cannonballs}', %s::jsonb) "
            "where moniker = %s",
            (json.dumps({"value": int(fort_resource(fort, "cannonballs"))}), fort["moniker"]),
        )

    cur.execute("update empyre.__player set resources = %s where moniker = %s", (json.dumps(a_res), attacker_row["moniker"]))
    # An attack costs one turn, win or lose (turncount is the daily count, play.py). Spent on the locked row.
    cur.execute(
        "update empyre.__player set turncount = coalesce(turncount, 0) + 1 where moniker = %s",
        (attacker_row["moniker"],),
    )
    cur.execute("update empyre.__island set resources = %s where moniker = %s", (json.dumps(i_res), islandmoniker))
    _write_news(cur, attacker_row["moniker"], owner_row["moniker"], islandmoniker, result)
    return a_res, i_res


def attack_island(args, attacker: str, islandmoniker: str, pool=None, config=None) -> dict:
    """Resolve an attack on ``islandmoniker`` by ``attacker``. Returns {"result": ..., "turn_spent": ...}.

    Raises ValueError when the attack is not allowed (own island, unowned, or no forts/cannons). Returns busy when a
    lock could not be taken in time, in which case nothing is written.
    """
    wait = lock_wait_seconds(config)
    try:
        with database.connect(args, pool=pool) as conn:
            with database.cursor(conn) as cur:
                _set_lock_timeout(cur, wait)
                island_row, forts = _lock_island(cur, islandmoniker)
                owner = island_row["playermoniker"]
                if owner is None:
                    raise ValueError("an unowned island cannot be attacked")
                if owner == attacker:
                    raise ValueError("you cannot attack your own island")
                # Lock the two players in moniker order, after the island, so every attack takes locks in one order.
                first, second = sorted({attacker, owner})
                rows = {m: _lock_player(cur, m) for m in (first, second)}
                attacker_row = rows[attacker]
                owner_row = rows[owner]

                stock = _stock_of(island_row["resources"])
                result = island_attack.attack_plan(
                    attacker=attacker,
                    owner=owner,
                    forts=forts,
                    attacker_soldiers=_soldiers_of(attacker_row["resources"]),
                    island_stock=stock,
                    attacker_stock=_stock_of(attacker_row["resources"]),
                    islandmoniker=islandmoniker,
                )
                _apply(cur, attacker_row, owner_row, island_row, forts, result, islandmoniker)
            conn.commit()
    except psycopg.errors.LockNotAvailable:  # SQLSTATE 55P03: lock_timeout expired
        return {"result": "busy", "turn_spent": False}
    except LockBusy:
        return {"result": "busy", "turn_spent": False}
    return {"result": result["winner"], "turn_spent": True}
