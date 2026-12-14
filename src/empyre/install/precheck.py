"""Install step: refuse unless zoid6's pool has been issued (zoid6 --install has run).

empyre's seeds are funded from zoid6_bank, so a missing pool stops the install before any write.
"""

import argparse

from bbsengine6 import io
from bbsengine6.bank.account import Account

POOL_ACCOUNT = "zoid6_bank"


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    """Runs only as part of the install (op "run"), never as a listed command."""
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("precheck needs conn= (the install's session)")
    account = Account(args).get(POOL_ACCOUNT, conn=conn)
    if account is None or int(account["balance"]) <= 0:
        io.echo(f"empyre --install: {POOL_ACCOUNT} has no pool; run 'zoid6 --install' first", level="error")
        return False
    return True
