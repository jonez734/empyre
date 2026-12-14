"""Install step: set empyre's accounts to coins, on the install's conn. Idempotent.

The shop, barbarian and Iron Works accounts, and each empyre player's account unless the same account is also a casino
player's (a shared account keeps its currency until its owner splits it). The update is guarded: only an account that
is not already coins changes.
"""

import argparse

from bbsengine6 import io

from empyre.bank_install import set_empyre_currency


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("currency needs conn= (the install's session)")
    result = set_empyre_currency(conn)
    if result.get("success") is not True:
        io.echo("empyre --install: empyre accounts not set to coins", level="error")
        return False
    return True
