"""Install step: the market town shop and its items and stock, on the install's conn. A rerun changes nothing.

The market is an unowned shop on ``trade.counterparty`` (default barbarians_bank). Fixed shop prices come from
player.RESOURCES and starting stock from empyre.json (market.seed).
"""

import argparse

from bbsengine6 import io

from empyre import player
from empyre.market import seed as market_seed
from empyre.install.helpers import ensure_items, ensure_town_shop

SHOP = "market"
ACCOUNT = "barbarians_bank"
LOCATION = "town"
MODULEPATH = "market.main"


def items_for_shop(config=None) -> dict:
    """The market's items: price and buy-back price from RESOURCES, starting stock from the market seed."""
    stock = market_seed.seed_stock(config)
    return {
        name: {
            "price": player.RESOURCES[name]["price"],
            "buyprice": player.RESOURCES[name]["buyprice"],
            "stock": stock[name],
        }
        for name in market_seed.ITEMS
    }


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("market needs conn= (the install's session)")
    ensure_town_shop(args, SHOP, LOCATION, market_seed.bank_account(), MODULEPATH,
                     kind="market", building_location="town", conn=conn)
    ensure_items(args, conn, SHOP, items_for_shop(kwargs.get("config")))
    io.echo("empyre --install: market ready", level="ok")
    return True
