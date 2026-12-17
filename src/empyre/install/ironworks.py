"""Install step: the Iron Works town shop and its items and stock, on the install's conn. A rerun changes nothing.

The shop record and its coin account come from empyre.install.helpers.ensure_town_shop; its account is configured by
``ironworks.counterparty`` (default ironworks_bank). Its items and starting stock come from zoid6.json via the seed.
"""

import argparse

from bbsengine6 import io

from empyre.install.helpers import ensure_items, ensure_town_shop
from empyre.town.ironworks import seed as ironworks_seed

SHOP = "ironworks"
ACCOUNT = "ironworks_bank"
LOCATION = "town"
MODULEPATH = "ironworks.main"


def items_for_shop(config=None) -> dict:
    """The Iron Works items and starting stock, from the zoid6 config."""
    return ironworks_seed.seed_items(config)


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("ironworks needs conn= (the install's session)")
    ensure_town_shop(args, SHOP, LOCATION, ironworks_seed.counterparty(), MODULEPATH,
                     kind="ironworks", building_location="town", conn=conn)
    ensure_items(args, conn, SHOP, items_for_shop(kwargs.get("config")))
    io.echo("empyre --install: ironworks ready", level="ok")
    return True
