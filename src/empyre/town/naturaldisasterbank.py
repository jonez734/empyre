import argparse

from bbsengine6 import io, util, member, bank

from .. import lib
from . import lib as townlib

# @since 20230106 moved from town.py
# @since 20200816


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return True


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return townlib.buildargs(args, **kwargs)


# @see https://github.com/Pinacolada64/ImageBBS/blob/master/v1.2/games/empire6/plus_emp6_town.lbl#L293
def main(args: argparse.Namespace, **kwargs) -> bool | None:
    player = kwargs.get("player")
    util.heading(
        "natural disaster bank"
    )  # , titlecolor="{bggray}{white}", hrcolor="{darkgreen}")
    lib.setbottombar(
        args, "natural disaster bank", player=player
    )  # "{bggray}{white}%s{/all}" % ("bank".ljust(terminalwidth)))
    coinres = player.getresource("coins")
    io.echo()
    from .. import buildings
    exchangerate = buildings.credit_to_coin_rate()  # coins per credit, from bank.credit_to_coin_rate (default 3)
    bank_service = bank.BankService(args)
    cr = bank_service.get_balance(player.moniker)
    io.echo(
        f"{{var:labelcolor}}You have {{var:valuecolor}}{util.pluralize(player.coins, **coinres)}{{var:labelcolor}} and {{var:valuecolor}}{util.pluralize(cr, 'credit', 'credits', emoji=':moneybag:')}{{/all}}"
    )
    if cr > 0:
        io.echo(
            f"{{var:labelcolor}}The exchange rate is {{var:valuecolor}}{util.pluralize(exchangerate, **coinres)} per credit{{/all}}.{{F6}}"
        )
        amount = io.inputinteger(
            f"{{var:promptcolor}}Exchange how many credits?: {{var:inputcolor}}",
            **kwargs,
        )
        io.echo("{/all}")
    else:
        io.echo("You have no credits")
        return

    if amount is None or amount < 1:
        return

    if args.debug is True:
        io.echo(f"empyre.town.bank.100: {credits=}", level="debug")

    if amount > cr:
        io.echo(
            f"{{var:labelcolor}}Get REAL! You only have {{var:valuecolor}}{util.pluralize(cr, **coinres)}{{var:labelcolor}}!"
        )
        return

    # Take the credits first, and only pay coins when the debit went through.
    debit = bank_service.remove_funds(player.moniker, amount, transaction_type="exchange", description="Exchange credits for coins")
    if not debit.get("success", False):
        io.echo(f"{{var:labelcolor}}Bank transaction failed: {{var:valuecolor}}{debit.get('message', 'unknown error')}", level="error")
        return
    bank_service.add_funds(player.moniker, amount * exchangerate, transaction_type="exchange", description="Exchange credits for coins")
    player.coins = bank_service.get_balance(player.moniker)

    player.save()

    io.echo(
        f"{{var:normalcolor}}You now have {{var:valuecolor}}{util.pluralize(player.coins, **coinres)}{{var:normalcolor}} and {{var:valuecolor}}{util.pluralize(cr, 'credit', 'credits', emoji=':moneybag:')}{{var:normalcolor}}"
    )
    lib.setbottombar(args, "natural disaster bank", player=player)
    return True
