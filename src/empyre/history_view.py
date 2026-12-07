"""Showing the end of turn history (handbook/todo/history-view.md).

The access rule: only a sysop is ever prompted for a moniker. Anyone else sees their own history, and a moniker they
type is ignored. A sysop who enters nothing sees their own. An unknown moniker reads nothing.

The data comes from empyre.history_turn (one row per subject and turn). Totals and ordering here are pure.
"""

from bbsengine6 import io, member

METRICS = ("births", "natural_deaths", "captured", "colony")
PAGE_SIZE = 10


def is_sysop(args, **kwargs) -> bool:
    return bool(member.checkflag(args, "SYSOP", **kwargs))


def player_exists(args, moniker: str, **kwargs) -> bool:
    from bbsengine6 import database

    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute("select 1 from empyre.__player where moniker = %s", (moniker,))
            return cur.fetchone() is not None


def resolve_subject(args, current: str, requested: str | None = None, **kwargs):
    """The moniker whose history to show, or None when a sysop named a player who does not exist.

    ``requested`` is ignored for a non-sysop. A sysop is prompted; a blank answer means their own history.
    """
    if not is_sysop(args, moniker=current, **kwargs):
        return current
    entered = io.inputstring("{promptcolor}history for moniker (blank for yours): {inputcolor}", "", **kwargs)
    entered = (entered or "").strip()
    if not entered:
        return current
    if not player_exists(args, entered, **kwargs):
        io.echo(f"no such player: {entered}", level="error")
        return None
    return entered


def totals_by_turn(rows: list) -> dict:
    """Column sums per turn across the islands in ``rows``. Empty input gives an empty result."""
    totals: dict = {}
    for row in rows:
        turn = row["turnts"]
        bucket = totals.setdefault(turn, {m: 0 for m in METRICS})
        for m in METRICS:
            bucket[m] += int(row.get(m) or 0)
    return totals


def order_newest_first(turns: list) -> list:
    return sorted(turns, reverse=True)


def paginate(items: list, size: int = PAGE_SIZE) -> list:
    """Split ``items`` into pages of ``size``, in order."""
    return [items[i : i + size] for i in range(0, len(items), size)]
