"""Forts: built on an island from timber, never carried on a ship (handbook/todo/sail-and-discovery.md).

Archive rules (mdl.emp.delx2.txt:50215-50221): 5 tons of timber per fort, and each fort adds 3 cannons.
A fort's monikers are "<island moniker> #<n>", with n the next free number for that island.

The database insert is passed in as ``insert``, so the rules here run without a database.
"""

import psycopg

TIMBER_PER_FORT: int = 5
CANNONS_PER_FORT: int = 3


def timber_needed(count: int) -> int:
    """Timber for ``count`` forts. A count of zero or less needs no timber."""
    if count <= 0:
        return 0
    return count * TIMBER_PER_FORT


def next_moniker(islandmoniker: str, existing: list) -> str:
    """The next fort moniker for an island: one more than the highest number already used there.

    A gap is not reused, so a removed fort's number is never given to a new one.
    """
    prefix = f"{islandmoniker} #"
    highest = 0
    for moniker in existing:
        if moniker.startswith(prefix):
            tail = moniker[len(prefix):]
            if tail.isdigit():
                highest = max(highest, int(tail))
    return f"{prefix}{highest + 1}"


def new_fort_resources() -> dict:
    """The resources a newly built fort starts with: its cannons."""
    return {"cannons": {"value": CANNONS_PER_FORT}}


def _island_timber(island: dict) -> int:
    entry = (island.get("resources") or {}).get("timber") or {}
    return int(entry.get("value") or 0)


def add_island_resource(island: dict, name: str, amount: int) -> None:
    """Add ``amount`` of resource ``name`` to an island's resources, creating the key if needed."""
    resources = island.setdefault("resources", {})
    entry = resources.get(name) or {}
    resources[name] = {"value": int(entry.get("value") or 0) + amount}


def assemble_on_island(island: dict, count: int, existing: list, insert) -> bool:
    """Build ``count`` forts on ``island`` from its timber.

    Refused (returns False, nothing changes) when ``count`` is not positive or the island has too little timber.
    On success, the timber is spent and one fort row is passed to ``insert`` per fort.
    """
    if count <= 0:
        return False
    cost = timber_needed(count)
    if _island_timber(island) < cost:
        return False

    islandmoniker = island["moniker"]
    add_island_resource(island, "timber", -cost)

    monikers = list(existing)
    for _ in range(count):
        moniker = next_moniker(islandmoniker, monikers)
        monikers.append(moniker)
        insert(
            {
                "moniker": moniker,
                "islandmoniker": islandmoniker,
                "resources": new_fort_resources(),
            }
        )
    return True


def take_cannons(fort: dict, amount: int) -> int:
    """Remove ``amount`` cannons from a fort, for loading onto its owner's ship. Returns the amount taken.

    Raises ValueError, leaving the fort unchanged, when ``amount`` is not positive or the fort holds fewer.
    """
    if amount <= 0:
        raise ValueError(f"amount must be positive, got {amount}")
    held = int(((fort.get("resources") or {}).get("cannons") or {}).get("value") or 0)
    if amount > held:
        raise ValueError(f"fort holds {held} cannons, cannot take {amount}")
    fort["resources"]["cannons"]["value"] = held - amount
    return amount


def count_for_player(args, moniker, **kwargs) -> int:
    """Forts over every island ``moniker`` owns: the number of empyre.__fort rows whose island is theirs.

    Returns 0 when the player owns no islands or no forts. Reads through ``pool`` (or ``conn``), as the island loader does.
    """
    sql = (
        "select count(f.moniker) from empyre.__fort as f "
        "join empyre.__island as i on (i.moniker = f.islandmoniker) "
        "where i.playermoniker = %s"
    )
    conn = kwargs.get("conn")
    pool = kwargs.get("pool")
    try:
        if conn is not None:
            with conn.cursor() as cur:
                cur.execute(sql, (moniker,))
                row = cur.fetchone()
        else:
            from bbsengine6 import database

            with database.connect(args, pool=pool) as c:
                with c.cursor() as cur:
                    cur.execute(sql, (moniker,))
                    row = cur.fetchone()
    except psycopg.errors.UndefinedTable:
        # A database installed before empyre.__fort exists has no forts. Count them as 0 until the schema is installed.
        return 0
    return int(row[0]) if row else 0
