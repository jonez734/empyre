import argparse

from bbsengine6 import io, util, database

from . import shownews_lib as lib


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return True


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return lib.buildargs(args, **kwargs)


def main(args: argparse.Namespace, **kwargs) -> bool | None:
    player = kwargs.get("player")
    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo("empyre.shownews.100: {pool=}", level="error")
        return False

    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            sql = "select * from empyre.newsentry order by datecreated desc"
            cur.execute(sql)

            if cur.rowcount == 0:
                io.echo("no entries")
                return True

            util.heading("empyre news")

            for entry in database.resultiter(cur, 10):  # iter_news(cur, 10):
                io.echo(
                    f"{{var:valuecolor}}{util.datestamp(entry['datecreated'], format='%d%b%y@%H%M (%a)')} {entry['playermoniker']}: {entry['message']}"
                )

    io.echo("{/all}")
    return True
