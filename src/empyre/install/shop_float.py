"""Install step: each shop's one-time float from empyre_bank, on the install's conn. A shop already funded is left alone.

create_shop_float moves the float from the pool into the shop's account in one transaction. On the install's conn it
commits and rolls back nothing itself, so a later failure undoes it with the rest of the install. The shops are seeded
in a fixed order, and the step stops at the first refused float.
"""

import argparse

from bbsengine6 import io

from empyre.shop_float import create_shop_float

SHOPS = ("ironworks", "market")


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("shop_float needs conn= (the install's session)")
    for shop in SHOPS:
        result = create_shop_float(args, shop, conn=conn)
        if result.get("success") is not True:
            io.echo(f"empyre --install: {shop} float not seeded: {result.get('message')}", level="error")
            return False
    return True
