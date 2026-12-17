"""Install step: create the configured Market and Iron Works counterparty accounts at zero, once, in coins.

The shops trade against the accounts in their shared Shop records. The accounts are not funded here; their one-time floats
are seeded later from empyre_bank. Each is written by bbsengine6 (Account.ensure) on the install's conn.
"""

import argparse

from bbsengine6 import io
from bbsengine6.bank.account import Account

from empyre.town.ironworks import seed as ironworks_seed
from empyre import trade_config

BARBARIANS_ACCOUNT = "barbarians_bank"


def counterparty_names(config=None) -> tuple[str, ...]:
    """The Market and Iron Works accounts, including configured replacements, once each."""
    names = (BARBARIANS_ACCOUNT, trade_config.counterparty(config), ironworks_seed.counterparty(config))
    return tuple(dict.fromkeys(names))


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
