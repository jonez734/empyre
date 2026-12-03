from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu

from . import lib as libempyre


def investment_menu_options(player, run, quit_action=None):
    """The investments menu as menu_next options. X is the exit, with Q as its alias.

    Each priced resource is an option keyed A, B, C... by its position, and Y shows the player's stats.
    ``run(item)`` is called with the chosen resource, or with None for Y. An item keyed X would clash with
    the exit, so it is refused at build time.
    """
    items = buildinvestmentoptions(player) or {}  # False when there is no player
    options = []
    for ch, data in items.items():
        if ch == "X":
            raise ValueError("investment item keyed 'X' clashes with the exit")
        options.append(
            MenuOption(
                letter=ch,
                label=data["name"].title(),
                action=lambda _s, ch=ch, data=data: run(ch, data),
            )
        )
    options.append(MenuOption(letter="Y", label="Your stats", action=lambda _s: run("Y", None)))
    options.append(
        MenuOption(
            letter="X",
            label="Exit",
            aliases=("Q",),
            action=quit_action or (lambda _s: None),
        )
    )
    return options


def buildinvestmentoptions(player):
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    investmentoptions = {}
    index = 0
    for name, data in player.resources.items():
        if "price" in data and data["price"] > 0:
            data["name"] = name
            investmentoptions[chr(65 + index)] = data
            index += 1
    return investmentoptions


def displayinvestmentoptions(investmentoptions):  # opts, player):
    maxlen = 0
    for ch, a in investmentoptions.items():  # player.attributes:
        name = a["name"] if "name" in a else ""
        if len(name) > maxlen:
            maxlen = len(name)

    # investopts = buildinvestopts(opts, player)
    for ch, a in investmentoptions.items():
        name = a["name"].title()
        price = a["price"]
        #        buf = "{var:empyre.highlightcolor}[%s]{/all}{green} %s: %s " % (ch, name.ljust(maxlen+2, "-"), " {:>6n}".format(price)) # int(terminalwidth/4)-2)
        buf = f"{{optioncolor}}[{ch}]{{/all}}{{labelcolor}} {name.ljust(maxlen + 2, '-')}: {{valuecolor}}{price:>6n} "  # % (ch, name.ljust(maxlen+2, "-"), " {:>6n}".format(price))
        io.echo(buf)

    io.echo(
        "{f6}{optioncolor}[Y]{labelcolor} Your stats{f6}{optioncolor}[Q]{labelcolor} Quit{/all}"
    )

    return


def init(args, **kwargs):
    return True


def investmentshelp(**kwargs: dict) -> None:
    player = kwargs["player"] if "player" in kwargs else None
    investmentoptions = buildinvestmentoptions(player)
    return displayinvestmentoptions(investmentoptions)


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    subparser = kwargs.get("subparser")
    return None


def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None

    util.heading("investments")

    done = False

    def run(ch, item):
        if item is None:
            io.echo("{optioncolor}Y{labelcolor} -- Your Stats")
            player.status()
            return
        name = item["name"]
        price = item["price"]
        io.echo(
            f"{{optioncolor}}{ch}{{labelcolor}} -- {name.title()} {util.pluralize(price, 'coin', 'coins', emoji=':moneybag:')} each"
        )
        res = player.getresource(name)
        libempyre.trade(args, player, **res)

    def quit_investments(_state=None):
        nonlocal done
        io.echo("{optioncolor}Q{labelcolor} -- Quit")
        done = True

    options = investment_menu_options(player, run, quit_action=quit_investments)
    # The prompt lists the keys the menu offers, built from the same options, so it cannot drift.
    keys = "".join(o.letter for o in options if o.letter != "X")
    displayinvestmentoptions(buildinvestmentoptions(player))

    while not done:
        prompt = f"{{promptcolor}}{util.pluralize(player.coins, 'coin', 'coins', emoji=':moneybag:')}{{f6}}Investments {{optioncolor}}[(X){keys}{{promptcolor}}]: {{inputcolor}}"
        choice = read_menu(
            prompt,
            options,
            state=player,
            mode="key",
            default="X",
            help=investmentshelp,
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True
    return True
