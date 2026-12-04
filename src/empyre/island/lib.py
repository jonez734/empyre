# from bbsengine6 import io
from bbsengine6 import database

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
