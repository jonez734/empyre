import argparse
from bbsengine6 import database, io, member, util

from . import lib

from .. import player as libplayer


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    # Every signed-in player may see the list. Sysops get the extra membermoniker column in main().
    return True


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return lib.buildargs(args, **kwargs)


# @see https://github.com/Pinacolada64/ImageBBS/blob/master/v1.2/games/empire6/Empire6.lbl#L69
def main(args: argparse.Namespace, **kwargs) -> bool | None:
    player = kwargs.get("player")
    def _work(conn):
        width = io.terminal.width() - 2
        sql = "select membermoniker, moniker from empyre.player order by (resources->'land'->>'value') desc"
        dat = ()
        with database.cursor(conn) as cur:
            cur.execute(sql, dat)
            if cur.rowcount > 0:
                io.echo(
                    f"{{/all}} {{boxcolor}}{{ulcorner}}{{hline:{width - 2}}}{{urcorner}}",
                    wordwrap=False,
                )
                io.echo(
                    f"{{boxcolor}} {{vline}}{{titlecolor}} moniker {'land'.rjust(width - 12)}{{/all}} {{boxcolor}}{{vline}}",
                    wordwrap=False,
                )
                io.echo(f"{{boxcolor}} {{rtee}}{{hline:{width - 2}}}{{ltee}}")

                sysop = member.checkflag(args, "SYSOP", conn=conn, **kwargs)
                me = getattr(player, "moniker", None)

                # Collect the rows first, so they can be printed a page at a time.
                rows = []
                for rec in database.resultiter(cur):
                    p = libplayer.load(args, rec["moniker"], conn=conn, **kwargs)
                    if sysop is True:
                        leftbuf = f"{p.moniker} ({p.membermoniker})"
                    else:
                        leftbuf = f"{p.moniker}"
                    rightbuf = f"{p.land:>6n}"
                    current = me is not None and p.moniker == me
                    rows.append((current, leftbuf, rightbuf))

                # One page fills the terminal, less the header, footer and prompt lines.
                pagesize = max(5, io.terminal.lines() - 6)
                for start in range(0, len(rows), pagesize):
                    for current, leftbuf, rightbuf in rows[start:start + pagesize]:
                        colour = "{listbox.item.highlighted}" if current else "{listbox.item.normal}"
                        io.setvar("cic", colour)
                        buf = f" {{boxcolor}}{{vline}}{colour} {leftbuf}{rightbuf.rjust(width - len(leftbuf) - 4)} {{boxcolor}}{{/all}}{{vline}}"
                        io.echo(buf, wordwrap=False)
                    if start + pagesize < len(rows):
                        io.echo("{promptcolor}[Enter] next, [Q] quit{/all}", wordwrap=False)
                        if io.inputstring("", "", **kwargs).strip().lower() in ("q", "x"):
                            break

                io.echo(
                    f" {{boxcolor}}{{llcorner}}{{hline:{width - 2}}}{{lrcorner}}",
                    wordwrap=False,
                )
            else:
                io.echo("no other rulers")
            return True

    util.heading("list players")
    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo(f"empyre.maint.listplayer.200: {pool=}", level="error")
        return False
    with database.connect(args, pool=pool) as conn:
        return _work(conn)
