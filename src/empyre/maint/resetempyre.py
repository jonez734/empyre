import argparse
from bbsengine6 import io, database, util as bbsutil, member

from . import lib
from .. import player as libplayer


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return member.checkflag(args, "SYSOP", **kwargs)


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return lib.buildargs(args, **kwargs)


def removeplayer(args, player, **kwargs):
    sql = "select count(id) from empyre.player"
    dbh = database.connect(args)
    cur = dbh.cursor()
    cur.execute(sql)
    if cur.rowcount == 0:
        io.echo("there are no players")
        return True
    elif cur.rowcount == 1:
        io.echo("there is one player")
    else:
        io.echo(f"empyre has {bbsutil.pluralize(cur.rowcount, 'player', 'players')}")

    if (
        io.inputboolean(
            "{promptcolor}proceed? {optioncolor}[yN]{promptcolor}: {inputcolor}",
            "N",
            **kwargs,
        )
        is True
    ):
        # Remove each player's empyre:global subscription before their player row goes.
        from empyre import global_channel

        cur.execute("select moniker from empyre.__player")
        for (moniker,) in cur.fetchall():
            global_channel.on_player_deleted(moniker, args=args)
        sql = "delete from empyre.__player"
        cur.execute(sql)
        dbh.commit()
        io.echo("player reset.")
    else:
        io.echo("aborted.")


def removeship(args, player, **kwargs):
    sql = "select count(name) from empyre.ship"
    dbh = database.connect(args)
    cur = dbh.cursor()
    cur.execute(sql)
    rec = cur.fetchone()
    rowcount = rec["count"] if "count" in rec else None
    shipres = dict(libplayer.SHIP_DISPLAY)
    io.echo(
        f"{{normalcolor}}empyre has {{valuecolor}}{bbsutil.pluralize(rowcount, **shipres)}"
    )
    if rowcount == 0:
        return True
    if (
        io.inputboolean(
            "{promptcolor}remove ships? {optioncolor}[yN]{promptcolor}: {inputcolor}",
            "N",
            **kwargs,
        )
        is True
    ):
        sql = "delete from empyre.__ship"
        cur = dbh.cursor()
        cur.execute(sql)
        dbh.commit()
        io.echo("{} deleted.".format(bbsutil.pluralize(cur.rowcount, **shipres)))


def removeisland(args, player, **kwargs):
    sql = "select count(name) from empyre.island"
    dbh = database.connect(args)
    cur = dbh.cursor()
    cur.execute(sql)
    if cur.rowcount == 0:
        return True
    io.echo(
        "empyre has {} {}".format(
            bbsutil.pluralize(cur.rowcount, "island", "islands"), cur.rowcount
        )
    )
    if io.inputboolean("remove islands? [yN]: {inputcolor}", "N", **kwargs) is True:
        sql = "delete from empyre.__island"
        cur.execute(sql)
        dbh.commit()
        io.echo(f"{bbsutil.pluralize(cur.rowcount, 'island', 'islands')} deleted.")


def main(args: argparse.Namespace, **kwargs) -> bool | None:
    player = kwargs.get("player")
    if (
        io.inputboolean(
            "{promptcolor}reset empyre? {optioncolor}[yN]{promptcolor}: {inputcolor}",
            "N",
            **kwargs,
        )
        is True
    ):
        removeship(args, player=player)
        #        removeisland(args, player=player)
        removeplayer(args, player=player)
    return True
