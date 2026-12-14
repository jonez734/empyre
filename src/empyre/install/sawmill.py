"""Install step: seed the one default sawmill on the install's conn. A rerun finds it and changes nothing.

create_sawmill (bank_install) debits zoid6's pool and credits the sawmill's coins account in one transaction. On the
install's conn it commits and rolls back nothing itself, so a later failure undoes it with the rest of the install.
"""

import argparse

from bbsengine6 import io

from empyre.bank_install import create_sawmill


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("sawmill needs conn= (the install's session)")
    result = create_sawmill(args, conn=conn)
    if result.get("success") is not True:
        io.echo(f"empyre --install: sawmill not seeded: {result.get('message')}", level="error")
        return False
    return True
