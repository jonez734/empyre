import json

from bbsengine6 import database

from empyre.dice import between

from .. import lib as libempyre


def checkmodule(args, modulename, **kwargs):
    return libempyre.checkmodule(args, f"island.{modulename}", **kwargs)


def runmodule(args, modulename, **kwargs):
    return libempyre.runmodule(args, f"island.{modulename}", **kwargs)


def sum_resource(rows, name) -> int:
    """Total of resource ``name`` across island rows. Each row is a dict with a ``resources`` jsonb value.

    A missing ``resources``, a missing ``name`` key, or a ``name`` entry with no ``value`` counts as 0.
    """
    total = 0
    for row in rows:
        resources = row.get("resources") or {}
        entry = resources.get(name) or {}
        total += int(entry.get("value") or 0)
    return total


def getresource(args, moniker, name, **kwargs) -> int:
    """Total of resource ``name`` across every island ``moniker`` owns (empyre.__island.playermoniker).

    Returns 0 when the player owns no islands. ``getresource(args, moniker, "serfs")`` is the island serfs total.
    """
    sql = "select resources from empyre.__island where playermoniker = %s"
    conn = kwargs.get("conn")
    pool = kwargs.get("pool")
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, (moniker,))
            rows = cur.fetchall()
    else:
        with database.connect(args, pool=pool) as c:
            with c.cursor() as cur:
                cur.execute(sql, (moniker,))
                rows = cur.fetchall()
    return sum_resource([{"resources": r[0]} for r in rows], name)


def add_resource(args, islandmoniker: str, name: str, amount: int, **kwargs) -> int:
    """Add ``amount`` of resource ``name`` to an island's stock. Returns the new total.

    Reads the current value from empyre.__island.resources, adds to it, and writes it back. Only the named key changes.
    """
    if amount <= 0:
        raise ValueError(f"amount must be positive, got {amount}")
    pool = kwargs.get("pool")
    conn = kwargs.get("conn")

    def _work(c):
        with c.cursor() as cur:
            cur.execute(
                "select resources from empyre.__island where moniker = %s for update", (islandmoniker,)
            )
            row = cur.fetchone()
            resources = (row[0] if row and row[0] else {}) or {}
            entry = resources.get(name) or {}
            total = int(entry.get("value") or 0) + amount
            resources[name] = {"value": total}
            cur.execute(
                "update empyre.__island set resources = %s where moniker = %s",
                (json.dumps(resources), islandmoniker),
            )
            return total

    if conn is not None:
        return _work(conn)
    with database.connect(args, pool=pool) as c:
        return _work(c)


def island_for_ship_location(location):
    """The island a ship is docked at, from its location ``island:<name>``. None when it is not at an island."""
    if not isinstance(location, str) or not location.startswith("island:"):
        return None
    name = location[len("island:"):]
    return name or None


def island_monikers_for(args, playermoniker, **kwargs) -> list:
    """Monikers of every island ``playermoniker`` owns (empyre.__island.playermoniker), in name order."""
    sql = "select moniker from empyre.__island where playermoniker = %s order by moniker"
    pool = kwargs.get("pool")

    def _work(c):
        with c.cursor() as cur:
            cur.execute(sql, (playermoniker,))
            return [r[0] for r in cur.fetchall()]

    with database.connect(args, pool=pool) as c:
        return _work(c)


def next_island_moniker(args, **kwargs) -> str:
    """A new island moniker: ``island-<n>``, one more than the highest number used."""
    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute("select moniker from empyre.__island where moniker like 'island-%'")
            numbers = []
            for (m,) in cur.fetchall():
                tail = m[len("island-"):]
                if tail.isdigit():
                    numbers.append(int(tail))
    return f"island-{(max(numbers) if numbers else 0) + 1}"


def find_unowned_island(args, sea, **kwargs):
    """An island at ``sea`` with no owner, as a dict with ``moniker`` and ``resources``. None when there is none or no DB."""
    pool = kwargs.get("pool")
    if pool is None and kwargs.get("conn") is None:
        return None
    sql_text = (
        "select moniker, resources from empyre.__island "
        "where location = %s and playermoniker is null order by moniker limit 1"
    )

    def _work(c):
        with c.cursor() as cur:
            cur.execute(sql_text, (sea,))
            row = cur.fetchone()
            if row is None:
                return None
            return {"moniker": row[0], "resources": row[1] or {}}

    conn = kwargs.get("conn")
    if conn is not None:
        return _work(conn)
    with database.connect(args, pool=pool) as c:
        return _work(c)


ISLAND_CONFIG = "empyre.json"
DEFAULT_MIN_ACRES = 500
DEFAULT_MAX_ACRES = 5000


def island_acre_bounds(path=None):
    """(min, max) acres for a new island, from ``island.min_acres`` and ``island.max_acres`` in empyre.json.

    Missing keys take the defaults. Bounds are floored at one acre, and swapped if given the wrong way round.
    """
    from pathlib import Path

    from bbsengine6.config import get_section, load_json_file

    section = get_section(load_json_file(Path(path or ISLAND_CONFIG)), "island")

    def _int(key, default):
        try:
            return int(section.get(key, default))
        except (TypeError, ValueError):
            return default

    lo = max(_int("min_acres", DEFAULT_MIN_ACRES), 1)
    hi = max(_int("max_acres", DEFAULT_MAX_ACRES), 1)
    return (lo, hi) if lo <= hi else (hi, lo)


def draw_island_acres(path=None) -> int:
    """A size in acres, drawn uniformly between the configured bounds (inclusive)."""
    lo, hi = island_acre_bounds(path)
    return between(lo, hi)
