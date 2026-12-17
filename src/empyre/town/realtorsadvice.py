import argparse

from bbsengine6 import database, io, util

from .. import lib as libempyre
from ..market import seed as market_seed
from . import lib as townlib


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return True


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return townlib.buildargs(args, **kwargs)


def main(args: argparse.Namespace, **kwargs) -> bool | None:
    player = kwargs.get("player")
    util.heading(": hood's real deals! :")
    libempyre.setbottombar(args, "town -> hood's real deals!", **kwargs)

    def _work(conn):

        # you have 10 shipyards, BSC
        # you have 10 acres of land
        # prompt = "You have {reverse}%s{/reverse} and {reverse}%s{/reverse}" % (pluralize(player.shipyards, "shipyard", "shipyards"), pluralize(player.credits, "credit", "credits"))
        # all of these are ints
        #    lib.trade(args, player, "shipyards", "shipyards", 2500+player.shipyards//2, "shipyard", "shipyards", "a")
        #    lib.trade(args, player, "ships", "ships", 5000, "ship", "ships", "a", ":anchor:")

        for name, (base, divisor) in market_seed.REALTOR_TRADES.items():
            res = player.getresource(name)
            res["price"] = base + int(res.get("value", 0)) // divisor
            libempyre.trade(
                args,
                player,
                name,
                shopmoniker=market_seed.MARKET,
                market_base=base,
                market_divisor=divisor,
                conn=conn,
                pool=kwargs.get("pool"),
                **res,
            )

        player.adjust()
        libempyre._save_trade_player(player, shopmoniker=market_seed.MARKET)

        return True

    conn = kwargs.get("conn", None)
    if conn is None:
        pool = kwargs.get("pool", None)
        if pool is None:
            io.echo(f"empyre.town.realtorsadvice.100: {pool=}", level="error")
            return False
        with database.connect(args, pool=pool) as conn:
            return _work(conn)
    return _work(conn)
