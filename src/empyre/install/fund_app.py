"""Install step: create empyre_bank in coins and fund it from zoid6's pool, once.

The account is written by bbsengine6 (Account.ensure, coins). The transfer is bbsengine6's install_app_account, on the
install's conn: it skips an account that is already funded, so a rerun moves nothing. The amount is zoid6's allocation
for empyre (zoid6.json, bank_accounts); an app missing from it is an error.
"""

import argparse

from bbsengine6 import io
from bbsengine6.bank import bank as bankmod
from bbsengine6.bank.account import Account

from empyre.bank_install import APP, POOL_ACCOUNT, amount_for


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("fund_app needs conn= (the install's session)")
    account = f"{APP}_bank"
    amount = amount_for(APP)
    Account(args).ensure(account, currency="coins", conn=conn)
    result = bankmod.BankService(args).install_app_account(APP, amount, pool=POOL_ACCOUNT, conn=conn)
    if result.get("success") is not True:
        io.echo(f"empyre --install: {account} not funded: {result.get('message')}", level="error")
        return False
    return True
