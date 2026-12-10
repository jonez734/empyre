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


def new_fort_resources(starting: int = CANNONS_PER_FORT, balls_per_cannon: int = 0) -> dict:
    """The resources a newly built fort starts with: its cannons, and cannonballs at ``balls_per_cannon`` each (0 by
    default, so a fort starts with no balls unless configured)."""
    starting = max(int(starting), 0)
    res = {"cannons": {"value": starting}}
    balls = starting * max(int(balls_per_cannon), 0)
    if balls:
        res["cannonballs"] = {"value": balls}
    return res


def balls_per_cannon(path=None) -> int:
    """fort.cannonballs_per_cannon from empyre.json, default 0 (cannons come without balls)."""
    from pathlib import Path
    import json

    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
        value = int(cfg.get("fort", {}).get("cannonballs_per_cannon", 0))
    except (OSError, ValueError, TypeError, AttributeError):
        return 0
    return max(value, 0)


def _island_timber(island: dict) -> int:
    entry = (island.get("resources") or {}).get("timber") or {}
    return int(entry.get("value") or 0)


def add_island_resource(island: dict, name: str, amount: int) -> None:
    """Add ``amount`` of resource ``name`` to an island's resources, creating the key if needed."""
    resources = island.setdefault("resources", {})
    entry = resources.get(name) or {}
    resources[name] = {"value": int(entry.get("value") or 0) + amount}


def assemble_on_island(island: dict, count: int, existing: list, insert, starting: int = CANNONS_PER_FORT) -> bool:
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
                "resources": new_fort_resources(starting),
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


def assemble(args, islandmoniker: str, count: int, **kwargs) -> bool:
    """Build ``count`` forts on an island from its stored timber, writing the island and the new fort rows.

    Returns False, and changes nothing, when the count is not positive or the island lacks the timber.
    """
    import json

    from bbsengine6 import database

    pool = kwargs.get("pool")

    def _work(c):
        with c.cursor() as cur:
            cur.execute(
                "select moniker, resources from empyre.__island where moniker = %s for update",
                (islandmoniker,),
            )
            row = cur.fetchone()
            if row is None:
                return False
            island = {"moniker": row[0], "resources": dict(row[1] or {})}
            cur.execute(
                "select moniker from empyre.__fort where islandmoniker = %s", (islandmoniker,)
            )
            existing = [r[0] for r in cur.fetchall()]
            inserted = []
            ok = assemble_on_island(island, count, existing, inserted.append, starting=fort_starting_cannons())
            if not ok:
                return False
            cur.execute(
                "update empyre.__island set resources = %s where moniker = %s",
                (json.dumps(island["resources"]), islandmoniker),
            )
            for fort in inserted:
                cur.execute(
                    "insert into empyre.__fort (moniker, islandmoniker, resources, datebuilt) "
                    "values (%s, %s, %s, now())",
                    (fort["moniker"], fort["islandmoniker"], json.dumps(fort["resources"])),
                )
            return True

    with database.connect(args, pool=pool) as c:
        return _work(c)


def load_cannons_to_manifest(fort: dict, manifest: dict, amount: int) -> int:
    """Move ``amount`` cannons from a fort onto a ship's manifest. Returns the amount moved.

    The fort gives up the cannons first; if it holds too few, ValueError is raised and neither side changes.
    """
    taken = take_cannons(fort, amount)
    entry = manifest.get("cannons") or {}
    manifest["cannons"] = {"value": int(entry.get("value") or 0) + taken}
    return taken


DEFAULT_CANNON_CAP: int = 4
CONFIG_FILE = "empyre.json"


def fort_starting_cannons(path=None) -> int:
    """Cannons a new fort starts with, from ``fort.starting_cannons`` (default 3). Never below 0, never above the cap."""
    from pathlib import Path

    from bbsengine6.config import get_section, load_json_file

    if path is None:
        path = Path(CONFIG_FILE)
    raw = get_section(load_json_file(Path(path)), "fort").get("starting_cannons", CANNONS_PER_FORT)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = CANNONS_PER_FORT
    return min(max(value, 0), fort_cannon_cap(path))


def fort_cannon_cap(path=None) -> int:
    """The most cannons one fort may hold, from the JSON key ``fort.cannon_cap`` (default 4). Never below 0."""
    from pathlib import Path

    from bbsengine6.config import get_section, load_json_file

    if path is None:
        path = Path(CONFIG_FILE)
    raw = get_section(load_json_file(Path(path)), "fort").get("cannon_cap", DEFAULT_CANNON_CAP)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_CANNON_CAP
    return max(value, 0)


def install_cannons(fort: dict, manifest: dict, amount: int, cap: int) -> int:
    """Move ``amount`` cannons from a ship's manifest into a fort, up to ``cap``. Returns the amount installed.

    Refused with ValueError, changing nothing, when ``amount`` is not positive, the ship has fewer cannons than that,
    or the fort would go past ``cap``.
    """
    if amount <= 0:
        raise ValueError(f"amount must be positive, got {amount}")
    aboard = int((manifest.get("cannons") or {}).get("value") or 0)
    if amount > aboard:
        raise ValueError(f"the ship carries {aboard} cannons, cannot install {amount}")
    held = int(((fort.get("resources") or {}).get("cannons") or {}).get("value") or 0)
    if held + amount > cap:
        raise ValueError(f"fort holds {held} of {cap} cannons, cannot install {amount}")
    manifest["cannons"]["value"] = aboard - amount
    fort.setdefault("resources", {}).setdefault("cannons", {})["value"] = held + amount
    return amount


def _fort_on_island(args, fort_moniker: str, islandmoniker: str, **kwargs) -> bool:
    """True when the fort exists and is on ``islandmoniker``."""
    from bbsengine6 import database

    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "select 1 from empyre.__fort where moniker = %s and islandmoniker = %s",
                (fort_moniker, islandmoniker),
            )
            return cur.fetchone() is not None


def _write_transfer(args, shipmoniker, fort_moniker, manifest, fort_resources, **kwargs) -> None:
    """Write the ship's manifest and the fort's cannons in one transaction."""
    import json

    from bbsengine6 import database

    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "update empyre.__ship set manifest = %s where moniker = %s",
                (json.dumps(manifest), shipmoniker),
            )
            cur.execute(
                "update empyre.__fort set resources = %s where moniker = %s",
                (json.dumps(fort_resources), fort_moniker),
            )


def transfer_install(args, shipmoniker: str, islandmoniker: str, fort: dict, manifest: dict, amount: int, cap: int, playermoniker=None, **kwargs) -> int:
    """Install ``amount`` cannons from a ship at ``islandmoniker`` into one of its forts, and write both sides.

    Refused with ValueError when the fort is not on this island, or the install breaks a rule (see install_cannons).
    Nothing is written unless the install is allowed.
    """
    if not _fort_on_island(args, fort["moniker"], islandmoniker, **kwargs):
        raise ValueError(f"fort {fort['moniker']} is not on {islandmoniker}")
    _require_owner(args, islandmoniker, playermoniker, **kwargs)
    moved = install_cannons(fort, manifest, amount, cap)
    _write_transfer(args, shipmoniker, fort["moniker"], manifest, fort["resources"], **kwargs)
    return moved


def transfer_remove(args, shipmoniker: str, islandmoniker: str, fort: dict, manifest: dict, amount: int, playermoniker=None, **kwargs) -> int:
    """Take ``amount`` cannons from one of the island's forts onto a ship, and write both sides.

    Refused with ValueError when the fort is not on this island, or the fort holds fewer than ``amount``.
    """
    if not _fort_on_island(args, fort["moniker"], islandmoniker, **kwargs):
        raise ValueError(f"fort {fort['moniker']} is not on {islandmoniker}")
    _require_owner(args, islandmoniker, playermoniker, **kwargs)
    moved = load_cannons_to_manifest(fort, manifest, amount)
    _write_transfer(args, shipmoniker, fort["moniker"], manifest, fort["resources"], **kwargs)
    return moved


def install_balls(args, playermoniker: str, islandmoniker: str, fortmoniker: str, amount: int, pool=None) -> dict:
    """Move ``amount`` cannonballs from a player into a fort on ``islandmoniker``, never past the fort's cap.

    The fort's cap is 10 balls per cannon (fort/cannonball.py). The fort and the player rows are locked and written in one
    transaction. Refused, with nothing written, when the fort is not on the island, the player holds fewer than ``amount``,
    or the fort would go past its cap.
    """
    import json

    from bbsengine6 import database

    from . import cannonball

    try:
        with database.connect(args, pool=pool) as conn:
            with database.cursor(conn) as cur:
                cur.execute(
                    "select islandmoniker, resources from empyre.__fort where moniker = %s for update",
                    (fortmoniker,),
                )
                fort = cur.fetchone()
                if fort is None or fort["islandmoniker"] != islandmoniker:
                    return {"success": False, "message": "that fort is not on this island"}
                cur.execute("select resources from empyre.__player where moniker = %s for update", (playermoniker,))
                player = cur.fetchone()
                if player is None:
                    return {"success": False, "message": f"no player named {playermoniker}"}
                pres = dict(player["resources"] or {})
                fres = dict(fort["resources"] or {})
                have = int((pres.get("cannonballs") or {}).get("value") or 0)
                held = int((fres.get("cannonballs") or {}).get("value") or 0)
                cannons = int((fres.get("cannons") or {}).get("value") or 0)
                cap = cannonball.cannonball_cap(cannons)
                left, after = cannonball.install_amount(have, held, amount, cap)
                pres["cannonballs"] = {"value": left}
                fres["cannonballs"] = {"value": after}
                cur.execute("update empyre.__player set resources = %s where moniker = %s",
                            (json.dumps(pres), playermoniker))
                cur.execute("update empyre.__fort set resources = %s where moniker = %s",
                            (json.dumps(fres), fortmoniker))
            conn.commit()
    except ValueError as e:
        return {"success": False, "message": str(e)}
    return {"success": True, "message": f"installed {amount} cannonballs in {fortmoniker}"}


def load_fort(args, fort_moniker: str, **kwargs):
    """A fort row as a dict with ``moniker``, ``islandmoniker`` and ``resources``. None when there is no such fort."""
    from bbsengine6 import database

    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "select moniker, islandmoniker, resources from empyre.__fort where moniker = %s",
                (fort_moniker,),
            )
            row = cur.fetchone()
    if row is None:
        return None
    return {"moniker": row[0], "islandmoniker": row[1], "resources": dict(row[2] or {})}


def _island_owner(args, islandmoniker: str, **kwargs):
    """The owner of an island (empyre.__island.playermoniker), or None when unclaimed."""
    from bbsengine6 import database

    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute("select playermoniker from empyre.__island where moniker = %s", (islandmoniker,))
            row = cur.fetchone()
    return row[0] if row else None


def fort_owner(args, islandmoniker: str, **kwargs):
    """A fort's owner is the owner of its island. None when the island is unclaimed."""
    return _island_owner(args, islandmoniker, **kwargs)


def _require_owner(args, islandmoniker: str, playermoniker, **kwargs) -> None:
    """Raise PermissionError unless ``playermoniker`` owns the fort's island."""
    owner = fort_owner(args, islandmoniker, **kwargs)
    if playermoniker is None or owner != playermoniker:
        raise PermissionError(f"{playermoniker!r} does not own the fort on {islandmoniker}")


def _claim_island(args, islandmoniker: str, playermoniker: str, **kwargs) -> bool:
    """Make ``playermoniker`` the owner of an unclaimed island (and so of its forts).

    Returns True only when a row changed, so a missing or already-owned island is never reported as claimed.
    """
    from bbsengine6 import database

    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "update empyre.__island set playermoniker = %s, status = 'claimed' "
                "where moniker = %s and playermoniker is null",
                (playermoniker, islandmoniker),
            )
            return cur.rowcount == 1


def claim_unclaimed(args, islandmoniker: str, playermoniker: str, **kwargs) -> bool:
    """Claim the island's forts for ``playermoniker`` if the island has no owner. False when it is already owned."""
    if fort_owner(args, islandmoniker, **kwargs) is not None:
        return False
    return _claim_island(args, islandmoniker, playermoniker, **kwargs)


# Stock items a fort holds (the island's possessions, split equally across its forts). Cannonballs are the fort's
# ammunition, spent in an island fight; cannons are the guns, which stay in place.
STOCK_KEYS = ("serfs", "grain", "cannons", "gold", "horses", "spices", "exports", "cannonballs")


def share_stock(stock: dict, count: int) -> list:
    """Split ``stock`` equally across ``count`` forts. The total is conserved: the remainder goes one unit at a time to the
    first forts. Returns one {item: amount} dict per fort."""
    if count <= 0:
        return []
    shares = [{} for _ in range(count)]
    for name, total in stock.items():
        total = int(total or 0)
        base, remainder = divmod(total, count)
        for i in range(count):
            shares[i][name] = base + (1 if i < remainder else 0)
    return shares


def fort_resource(fort: dict, name: str) -> int:
    """One resource of a fort, 0 when it has none."""
    res = fort.get("resources") or {}
    return int((res.get(name) or {}).get("value") or 0)
