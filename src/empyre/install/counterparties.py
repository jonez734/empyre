"""Install step: create the trading counterparty accounts at zero, once, in coins.

The barbarians (trade()) and the Iron Works trade against these accounts. They are not funded: they hold what they take
in. Each is written by bbsengine6 (Account.ensure) on the install's conn. A rerun finds each account and changes nothing.
"""

import argparse

from bbsengine6 import io
from bbsengine6.bank.account import Account

from empyre.town.ironworks import seed as ironworks_seed

BARBARIANS_ACCOUNT = "barbarians_bank"


def counterparty_names(config=None) -> tuple[str, ...]:
    """The counterparty accounts, in a fixed order: the barbarians, then the Iron Works' counterparty."""
    return (BARBARIANS_ACCOUNT, ironworks_seed.counterparty(config))


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("counterparties needs conn= (the install's session)")
    for name in counterparty_names(kwargs.get("config")):
        Account(args).ensure(name, currency="coins", conn=conn)
    io.echo("empyre --install: counterparty accounts ready", level="ok")
    return True
