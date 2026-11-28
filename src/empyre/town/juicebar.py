import argparse

from bbsengine6 import io, database, member, util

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


def main(args: argparse.Namespace, **kwargs) -> bool | None:
    done = False
    while not done:
        choices = "H"
        if member.checkflag(args, "sysop", **kwargs) is True:
            choices += "Z"
        ch = io.inputchoice(
            f"{{var:promptcolor}}juicebar {{var:optioncolor}}[HX]{{var:promptcolor}}: {{var:inputcolor}}",
            choices + "XQ",
            "X",
            help=juicebarhelp,
            **kwargs,
        )
        if ch == "X" or ch == "Q":
            io.echo("Exit")
            done = True
        elif ch == "H":
            io.echo("hire mercs")
        elif ch == "Z":
            io.echo("maint")
            z(args)
