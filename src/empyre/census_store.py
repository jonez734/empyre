"""Database side of the island census: history rows and serf changes, one transaction per play.

The census maths is in empyre.census (pure). This module reads each owned island's serfs, computes the census, writes
its metrics to empyre.__history under the play's turnts, and applies the serf change to the island's resources. All of
it is one transaction: if any write fails, nothing is kept.

Re-running the same play (same turnts) must not change serfs twice. The history upsert is keyed on turnts, so the first
run for a play records its figures; a repeat run recomputes the same metrics and leaves serfs at the value the first run
produced, by skipping the serf change when the play already has island rows.
"""

import json

from bbsengine6 import database

from . import census

# History metric name -> key in empyre.census.island_census(). The history names are the stored contract; the census keys
# are internal. Keep both in this one table.
METRICS = {
    "births": "births",
    "natural_deaths": "deaths",
    "captured": "captured",
    "colony": "colony",
}


def _island_rows(cur, playermoniker):
    cur.execute(
        "select moniker, resources from empyre.__island where playermoniker = %s order by moniker",
        (playermoniker,),
    )
    return cur.fetchall()


def _serfs_of(resources):
    return int(((resources or {}).get("serfs") or {}).get("value") or 0)


def _play_already_recorded(cur, islandmoniker, turnts):
    cur.execute(
        "select 1 from empyre.__history where subjecttype = 'island' and subjectkey = %s and turnts = %s limit 1",
        (islandmoniker, turnts),
    )
    return cur.fetchone() is not None


def _write_history(cur, islandmoniker, turnts, figures):
    for metric, key in METRICS.items():
        cur.execute(
            """
            insert into empyre.__history (subjecttype, subjectkey, turnts, metric, value)
            values ('island', %s, %s, %s, %s)
            on conflict (subjecttype, subjectkey, turnts, metric)
            do update set value = excluded.value, datecreated = now()
            """,
            (islandmoniker, turnts, metric, int(figures[key])),
        )


def _set_serfs(cur, islandmoniker, resources, serfs):
    resources = dict(resources or {})
    resources["serfs"] = {"value": serfs}
    cur.execute(
        "update empyre.__island set resources = %s where moniker = %s",
        (json.dumps(resources), islandmoniker),
    )


def run_island_census(args, playermoniker, turnts, pool=None, captured=None, colony=None, before_commit=None):
    """Compute and record the census for every island ``playermoniker`` owns, for the play at ``turnts``.

    ``captured`` and ``colony`` map island moniker to serfs gained this play (default none). ``before_commit(conn)``,
    when given, runs on the same connection before the single commit, so a caller's own writes (the player's serfs)
    share this transaction: if it raises, the island history and serf changes are rolled back too.

    Returns the per-island census dicts from empyre.census, in island name order; an empty list when the player owns
    no islands.
    """
    captured = captured or {}
    colony = colony or {}
    results = []
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            for row in _island_rows(cur, playermoniker):
                islandmoniker = row["moniker"] if isinstance(row, dict) else row[0]
                resources = row["resources"] if isinstance(row, dict) else row[1]
                serfs = _serfs_of(resources)
                island = census.island_census(
                    serfs,
                    moniker=islandmoniker,
                    captured=int(captured.get(islandmoniker, 0)),
                    colony=int(colony.get(islandmoniker, 0)),
                )
                first_run = not _play_already_recorded(cur, islandmoniker, turnts)
                _write_history(cur, islandmoniker, turnts, island)
                if first_run:
                    _set_serfs(cur, islandmoniker, resources, island["end"])
                results.append(island)
        if before_commit is not None:
            before_commit(c)
        c.commit()
    return results
