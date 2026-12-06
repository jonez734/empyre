from bbsengine6 import io, util, bank

from .. import lib as libempyre


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


# @see empire6/plus_emp6_tourney.lbl#L2
def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        io.echo("You do not exist! Go Away!")
        return False
    otherplayer = kwargs["otherplayer"] if "otherplayer" in kwargs else None
    if player.moniker == otherplayer.moniker:
        if (
            io.inputboolean(
                "You cannot joust against yourself! Big mistake! Continue?: ",
                "N",
                **kwargs,
            )
            is True
        ):
            loss = util.diceroll(player.land // 2)
            player.land -= loss
            landres = player.getresource("land")
            io.echo(f"You lost {util.pluralize(loss, **landres)}")
            return True
        # Declining the self-joust stops here. It must not fall through to a normal joust against yourself.
        io.echo("Wise choice. The joust is cancelled.")
        return True

    libempyre.setbottombar(args, "joust", player=player)

    io.echo(f"joust.100: {otherplayer=}", level="debug")

    if player.horses == 0:
        io.echo("You do not have a :horse: horse for your noble to use!")
        return True

    if player.serfs < 900:
        io.echo("Not enough serfs attend. The joust is cancelled.")
        return True

    if otherplayer is None or otherplayer.nobles < 2:
        io.echo("Your opponent does not have enough nobles.")
        return True

    io.echo("{f6:2}Your Noble mounts his mighty steed and aims his lance... ")
    # @see empire6/plus_emp6_tourney.lbl#L9-L22
    if player.nobles > otherplayer.nobles * 2:
        # The lance knocks a target noble to the ground: he swears loyalty to the attacker.
        player.nobles += 1
        otherplayer.nobles -= 1
        io.echo(
            "Your noble's lance knocks their opponent to the ground. They get up and swear loyalty to you!"
        )
        from ..global_channel import news_text

        libempyre.newsentry(
            args,
            news_text(
                "news_joust_won",
                {"empyre.attackermoniker": player.moniker, "empyre.targetmoniker": otherplayer.moniker},
            ),
            player=player,
        )
    else:
        # The target's lance pierces armour: the attacker's noble is badly injured and joins the target's army.
        player.nobles -= 1
        otherplayer.nobles += 1
        io.echo(
            "Your opponent's lance pierces armor. Your noble, badly injured, joins your opponent's army!"
        )
        player.adjust()
        player.save()
        otherplayer.adjust()
        otherplayer.save()
        return True

    lost = []
    gained = []
    tournament_outcome(args, player, lost, gained)

    res = []
    if len(lost) > 0:
        res.append("lost " + util.oxfordcomma(lost))
    if len(gained) > 0:
        res.append("gained " + util.oxfordcomma(gained))

    if len(res) > 0:
        io.echo("You have %s" % (util.oxfordcomma(res)))

    player.adjust()
    player.save()

    otherplayer.adjust()
    otherplayer.save()

    return True


def tournament_outcome(args, player, lost, gained):
    """The archive's 10-way tournament roll (plus_emp6_tourney.lbl tourney1-10). Mutates the player and the lists."""
    bank_service = bank.BankService(args)
    x = util.diceroll(10)
    io.echo(f"{x=}", level="debug")
    if x == 1:
        player.land += 100
        gained.append("100 acres")
    elif x == 2:
        player.land -= 100
        if player.land < 1:
            lost.append("last acre")
        else:
            lost.append("100 acres")
    elif x == 3:
        # Report the coins only when the bank accepted the credit.
        if libempyre.bank_transact(lambda: bank_service.add_funds(player.moniker, 1000, transaction_type="joust_win", description="Joust winnings")):
            player.coins = bank_service.get_balance(player.moniker)
            gained.append("1000 coins")
    elif x == 4:
        if player.coins >= 1000:
            if libempyre.bank_transact(lambda: bank_service.remove_funds(player.moniker, 1000, transaction_type="joust_loss", description="Joust loss")):
                player.coins = bank_service.get_balance(player.moniker)
                lost.append("1000 coins")
    elif x == 5:
        player.nobles += 1
        gained.append("1 noble")
    elif x == 6:
        if player.nobles > 0:
            player.nobles -= 1
            if player.nobles < 1:
                lost.append("your last noble")
                player.nobles = 0
            else:
                lost.append("1 noble")
    elif x == 7:
        player.grain += 7000
        gained.append("7000 bushels")
    elif x == 8:
        if player.grain >= 7000:
            player.grain -= 7000
            lost.append("7000 bushels")
    elif x == 9:
        player.shipyards += 1
        gained.append("1 shipyard")
        player.land += 100
        gained.append("100 acres")
    elif x == 10:
        if player.shipyards > 0:
            player.shipyards -= 1
            lost.append("1 shipyard")
        if player.land >= 100:
            player.land -= 100
            lost.append("100 acres")
