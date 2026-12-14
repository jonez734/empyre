"""Install step: create the empyre schema, owned by zoid6, before any object is written. Idempotent.

The owner gate (empyre.startup.checkempyre.main) creates the schema AUTHORIZATION zoid6 when it is missing, leaves a correct
one alone, reassigns a wrong owner, and refuses when a SECURITY DEFINER helper is owned outside the allow-list. It runs on
the install's conn, so the schema exists for the objects step and every seed that follows.
"""

import argparse

from bbsengine6 import io

from empyre.startup import checkempyre


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("schema needs conn= (the install's session)")
    if checkempyre.main(args, conn=conn) is not True:
        io.echo("empyre --install: the empyre schema could not be created or owned by zoid6", level="error")
        return False
    return True
