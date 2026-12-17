"""Install step: backfill and enforce the Building base for every Empyre Shop."""

import argparse

from bbsengine6 import database, io


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("buildings needs conn= (the install's session)")
    if database.importsql(args, "migrate_shop_buildings.sql", package="empyre.sql", conn=conn) is False:
        io.echo("empyre --install: Shop-to-Building migration failed", level="error")
        return False
    return True
