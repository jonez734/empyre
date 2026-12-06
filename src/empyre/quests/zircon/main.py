"""Quest 9: Seek Arch-Mage Zircon's Help. A gamble: the gift roll decides, and a failed roll may enrage him.

Source: archive/empire6/mdl.emp.delx3.txt:50580-50805 (the Zircon branch), with the setup and outcomes in
archive/empire6/zircon-intro.txt and zircon-lose.txt.

Roll sequence, as the archive does it:
  1. Gift roll: usr(40)+1 <= 18 wins (18/40). The sysop override applies here.
  2. Win: three tier rolls of usr(5)+1, where 5 is nothing. Then independent gift rolls: 2 more turns (3/20), 10 tons of
     exports (3/20), a dragon (3/50).
  3. Lose: enrage roll usr(30)+1 <= 4 (4/30). Enraged, Zircon takes the losses. Otherwise he "can't see you now" and
     nothing is taken.
"""

from bbsengine6 import bank, io, util

from ... import lib
from ...global_channel import news_text
from .. import roll
from ...dice import die

# Gift roll: win on 1-18 of 40 (archive usr(40)+1 < 19).
WIN_DICE = [(40, 1)]
WIN_AT_OR_BELOW = 18

# Enrage roll after a lost gift roll: enraged on 1-4 of 30 (archive usr(30)+1 <= 4).
RAGE_DICE = [(30, 1)]
RAGE_AT_OR_BELOW = 4

# Gift tiers. Each tier is one roll of 1-5; the entry is the gift for that face, and [] is nothing.
# Each gift is (player resource, amount). Coins go through the bank.
TIER1 = [
    [("land", 8000)],
    [("coins", 30000)],
    [("nobles", 5)],
    [("grain", 40000)],
    [],
]
TIER2 = [
    [("serfs", 1000)],
    [("shipyards", 4)],
    # 10 tons of timber is the archive's cost of two forts (5 tons each, delx2.txt:50215-50219). Forts are built on an
    # island from timber; they are not granted directly.
    [("timber", 10), ("cannons", 8)],
    [("horses", 50)],
    [],
]
TIER3 = [
    [("foundries", 4)],
    [("markets", 10)],
    [("mills", 10)],
    [("spices", 10)],
    # 12 tons of timber is four ships' worth (3 tons each, delx2.txt:50209-50213). Ships are rows, not a counter.
    [("timber", 12)],
]

# Extra gifts, each its own roll. (dice, win at or below, resource, amount)
EXTRA_GIFTS = [
    ([(20, 1)], 3, "turns", 2),
    ([(20, 1)], 3, "exports", 10),
    ([(50, 1)], 3, "dragons", 1),
]


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def _give(player, bank_service, resource, amount, gifts):
    """Add a gift to the player and record its text. Coins go through the bank."""
    if resource == "turns":
        # Archive x(29)=x(29)-2: turns are returned. Floored at 0 here, a port-side guard.
        player.turncount = max(0, player.turncount - amount)
        gifts.append(f"{amount} more turns")
        return
    if resource == "coins":
        bank_service.add_funds(
            player.moniker,
            amount,
            transaction_type="quest_reward",
            description="Zircon quest reward",
        )
        player.coins = bank_service.get_balance(player.moniker)
    else:
        setattr(player, resource, getattr(player, resource) + amount)
    res = player.getresource(resource)
    gifts.append(util.pluralize(amount, **res))


def _tier(player, bank_service, tier, gifts):
    face = die(5)
    for resource, amount in tier[face - 1]:
        _give(player, bank_service, resource, amount, gifts)


def _losses(player, bank_service):
    """The enraged losses, as the archive takes them (delx3.txt:50796-50799).

    The archive subtracts, then floors: acres below 2001 become 100, gold below 9001 becomes 1000, nobles below 5
    become 1, serfs below 601 become 100. These floors are reproduced as written.
    """
    acres = player.land - 2000
    if acres < 2001:
        acres = 100
    player.land = acres

    # Gold: the balance drops by 9000, and is set to 1000 when the result would be under 9001 (archive x(3) floor).
    balance = bank_service.get_balance(player.moniker)
    target = balance - 9000
    if target < 9001:
        target = 1000
    debit = balance - target
    if debit > 0:
        bank_service.remove_funds(
            player.moniker, debit, transaction_type="quest_cost", description="Zircon enraged"
        )
    elif debit < 0:
        bank_service.add_funds(
            player.moniker, -debit, transaction_type="quest_cost", description="Zircon enraged"
        )
    player.coins = bank_service.get_balance(player.moniker)

    nobles = player.nobles - 4
    if nobles < 5:
        nobles = 1
    player.nobles = nobles

    serfs = player.serfs - 600
    if serfs < 601:
        serfs = 100
    player.serfs = serfs


# @see https://github.com/Pinacolada64/ImageBBS/blob/e9f033af1f0b341d0d435ee23def7120821c3960/v1.2/games/empire6/mdl.emp.delx3.txt#L362
def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    bank_service = bank.BankService(args)

    if roll.attempt(args, WIN_DICE, WIN_AT_OR_BELOW, **kwargs) is True:
        gifts = []
        _tier(player, bank_service, TIER1, gifts)
        _tier(player, bank_service, TIER2, gifts)
        _tier(player, bank_service, TIER3, gifts)
        for dice, at_or_below, resource, amount in EXTRA_GIFTS:
            if roll.roll_total(dice) <= at_or_below:
                _give(player, bank_service, resource, amount, gifts)

        for gift in gifts:
            io.echo(f"{{var:labelcolor}}Zircon gives you {{var:valuecolor}}{gift}{{/all}}")
        lib.newsentry(args, news_text("news_zircon_completed", {}), player=player)
        player.adjust()
        player.save()
        return True

    if roll.roll_total(RAGE_DICE) <= RAGE_AT_OR_BELOW:
        io.echo("Your brash and superior attitude has enraged Zircon!! He demands restitution for your insults!!!")
        _losses(player, bank_service)
        lib.newsentry(args, news_text("news_zircon_enraged", {}), player=player)
    else:
        io.echo("Zircon can't see you now!")
    player.adjust()
    player.save()
    return False
