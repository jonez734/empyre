"""`empyre history`: show a player's end of turn history per island, newest turn first, with totals.

A sysop is asked for a moniker (blank for their own). Anyone else sees their own history. The access and totals rules
live in history_view; this module reads the rows and prints them one page at a time.
"""

from bbsengine6 import database, io, util

from . import history_view


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def _rows(args, moniker, pool=None):
    sql = (
        "select subjectkey, turnts, births, natural_deaths, captured, colony "
        "from empyre.history_turn where subjecttype = 'island' and subjectkey in "
        "(select moniker from empyre.__island where playermoniker = %s) "
        "order by turnts desc, subjectkey"
    )
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(sql, (moniker,))
            return cur.fetchall()


def main(args, **kwargs):
    player = kwargs.get("player", None)
    current = getattr(player, "moniker", None) if player is not None else None
    if current is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    subject = history_view.resolve_subject(args, current=current, **kwargs)
    if subject is None:
        return False

    util.heading("history")
    rows = _rows(args, subject, pool=kwargs.get("pool"))
    if not rows:
        io.echo("No island history yet.")
        return True

    dicts = [
        {
            "turnts": str(r[1]),
            "subjectkey": r[0],
            "births": r[2],
            "natural_deaths": r[3],
            "captured": r[4],
            "colony": r[5],
        }
        for r in rows
    ]
    totals = history_view.totals_by_turn(dicts)
    for page in history_view.paginate(history_view.order_newest_first(list(totals))):
        for turn in page:
            t = totals[turn]
            io.echo(f"{{labelcolor}}{turn}")
            for m in history_view.METRICS:
                io.echo(f"{{labelcolor}}  {m:<15}{{valuecolor}}{t[m]:>8n}")
            io.echo()
    return True
