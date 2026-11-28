import argparse

from bbsengine6 import io, database, member, util
from bbsengine6.menu_next import MenuOption, read_menu

from . import lib


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return lib.buildargs(args, **kwargs)


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return True


def checkavailable(args, **kwargs):
    def _work(conn):
        sql: str = "select * from empyre.mercs where hiredbymoniker is null"
        dat: tuple = ()
        with database.cursor(conn) as cur:
            cur.execute(sql, dat)
            if cur.rowcount == 0:
                io.echo("no teams available for hire")
                return False
            return True

    try:
        conn = kwargs.get("conn", None)
        if conn is None:
            pool = kwargs.get("pool", None)
            if pool is None:
                io.echo(
                    f"empyre.town.juicebar.checkavailable.120: {pool=}", level="error"
                )
                return False
            with database.connect(args, pool=pool) as conn:
                return _work(conn)
        return _work(conn)
    except Exception:
        io.echo("town.juicebar.checkavailable.100: exception {e}", level="error")
        raise


def z(args, **kwargs):
    def _gettotalmercs(cur):
        sql: str = "select count(moniker) from empyre.mercs"
        cur.execute(sql)
        if cur.rowcount == 0:
            return None
        return cur.fetchone()["count"]

    cur = kwargs.get("cur", None)
    if cur is None:
        with database.connect(args) as conn:
            with database.cursor(conn) as cur:
                totalmercs = _gettotalmercs(cur)
    else:
        totalmercs = _gettotalmercs(cur)

    io.echo(
        f"{{var:valuecolor}}{util.pluralize(totalmercs, 'mercenary team', 'mercenary teams')}{{var:labelcolor}} in the game."
    )


def juicebarhelp(**kwargs):
    args = kwargs.get("args", None)
    io.echo("[H] Hire Mercs")
    if member.checkflag(args, "sysop", **kwargs) is True:
        io.echo("[Z] Maint")
    io.echo("[X] Exit Juice Bar")


def juicebar_menu_options(run, quit_action=None, sysop: bool = False):
    """The juice bar menu as menu_next options. X is the exit, with Q as its alias.

    ``run(key, title)`` runs H and, for a sysop, Z. Z is not offered to anyone else.
    """
    options = [
        MenuOption(letter="H", label="Hire Mercs", action=lambda _s: run("H", "Hire Mercs")),
    ]
    if sysop:
        options.append(
            MenuOption(letter="Z", label="Maint", action=lambda _s: run("Z", "Maint"))
        )
    options.append(
        MenuOption(
            letter="X",
            label="Exit Juice Bar",
            aliases=("Q",),
            action=quit_action or (lambda _s: None),
        )
    )
    return options


def main(args: argparse.Namespace, **kwargs) -> bool | None:
    sysop = member.checkflag(args, "sysop", **kwargs) is True

    def run(key, title):
        if key == "H":
            io.echo("hire mercs")
        elif key == "Z":
            io.echo("maint")
            z(args)

    def quit_juicebar(_state=None):
        io.echo("Exit")

    done = False
    while not done:
        options = juicebar_menu_options(run, quit_action=quit_juicebar, sysop=sysop)
        # The prompt lists the keys the menu offers, built from the same options, so it cannot drift.
        keys = "".join(o.letter for o in options if o.letter != "X")
        choice = read_menu(
            f"{{var:promptcolor}}juicebar {{var:optioncolor}}[(X){keys}]{{var:promptcolor}}: {{var:inputcolor}}",
            options,
            state=None,
            mode="key",
            default="X",
            help=juicebarhelp,
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True
