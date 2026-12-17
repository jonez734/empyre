from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu

from .. import lib as libempyre

from .. import player as _player
from .seed import MARKET

# (name, base price, divisor). The base comes from player.RESOURCES (one source with the shop seed). Land has no
# RESOURCES price, so its base stays a literal. The divisor only drives the scaling in this module.
_DIVISORS = {"grain": 50, "land": 100, "horses": 20, "timber": 50, "spices": 10}
TRADES = [
    (name, _player.RESOURCES[name]["price"] if "price" in _player.RESOURCES[name] else base, _DIVISORS[name])
    for name, base in (("grain", 12), ("land", 15), ("horses", 80), ("timber", 25), ("spices", 150))
]


def market_menu_options(run, quit_action=None):
    """The market menu as menu_next options. X is the exit, with Q as its alias.

    Each trade is keyed by the first letter of its resource, and Y shows the player's stats.
    ``run(name, base_price, divisor)`` is called for a trade, and ``run(None, None, None)`` for Y.
    A trade keyed X would clash with the exit, so it is refused at build time.
    """
    options = []
    for name, base_price, divisor in TRADES:
        letter = name[0].upper()
        if letter == "X":
            raise ValueError(f"market trade {name!r} keyed 'X' clashes with the exit")
        options.append(
            MenuOption(
                letter=letter,
                label=name.capitalize(),
                action=lambda _s, n=name, b=base_price, d=divisor: run(n, b, d),
            )
        )
    options.append(
        MenuOption(letter="Y", label="Your stats", action=lambda _s: run(None, None, None))
    )
    options.append(
        MenuOption(
            letter="X",
            label="Exit",
            aliases=("Q",),
            action=quit_action or (lambda _s: None),
        )
    )
    return options


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    subparser = kwargs.get("subparser")
    return None


def markethelp(**kwargs):
    player = kwargs.get("player", None)
    if player is None:
        return False

    maxlen = max(len(name) for name, _, _ in TRADES)

    for name, base_price, divisor in TRADES:
        current = player.getresource(name).get("value", 0)
        price = base_price + current // divisor
        label = f"[{name[0].upper()}] {name.capitalize().ljust(maxlen + 2, '-')}: {price:>6n}"
        io.echo(f"{{optioncolor}}{label}{{valuecolor}}")

    io.echo(
        "{f6}{optioncolor}[Y]{labelcolor} Your stats{f6}{optioncolor}[X]{labelcolor} Exit{/all}"
    )
    return True


def main(args, **kwargs):
    player = kwargs.get("player", None)
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    util.heading(": coin exchange :")
    libempyre.setbottombar(args, "market", player=player)

    done = False

    def run(name, base_price, divisor):
        if name is None:
            io.echo("{optioncolor}Y{labelcolor} -- Your Stats")
            player.status()
            return
        res = player.getresource(name)
        current = res.get("value", 0)
        res["price"] = base_price + current // divisor
        io.echo(
            f"{{optioncolor}}{name[0].upper()}{{labelcolor}} -- {name.capitalize()} {util.pluralize(res['price'], 'coin', 'coins', emoji=':moneybag:')} each"
        )
        libempyre.trade(
            args,
            player,
            name,
            shopmoniker=MARKET,
            market_base=base_price,
            market_divisor=divisor,
            pool=kwargs.get("pool"),
            **res,
        )
        player.adjust()
        libempyre._save_trade_player(player, shopmoniker=MARKET)

    def quit_market(_state=None):
        nonlocal done
        io.echo("{optioncolor}Q{labelcolor} -- Quit")
        done = True

    options = market_menu_options(run, quit_action=quit_market)
    # The prompt lists the keys the menu offers, built from the same options, so it cannot drift.
    keys = "".join(o.letter for o in options if o.letter != "X")

    while not done:
        markethelp(player=player)

        prompt = f"{{promptcolor}}{util.pluralize(player.coins, 'coin', 'coins', emoji=':moneybag:')}{{f6}}Market {{optioncolor}}[(X){keys}{{promptcolor}}]: {{inputcolor}}"
        choice = read_menu(
            prompt,
            options,
            state=player,
            mode="key",
            default="X",
            help=markethelp,
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True

    return True


def getprices(args, holdings=None) -> list:
    """The market's trades with their current price: ``base + holding // divisor``, the same rule the menu shows.

    ``holdings`` maps a resource name to the holding the price is for; a missing name counts as 0, so with no holdings every
    trade is at its base. Returns a list of {name, price, base, divisor}, in TRADES order. ``args`` is unused for now and kept
    so the handler's call matches the other market entry points.
    """
    holdings = holdings or {}
    rows = []
    for name, base_price, divisor in TRADES:
        current = int(holdings.get(name, 0) or 0)
        rows.append({"name": name, "price": base_price + current // divisor, "base": base_price, "divisor": divisor})
    return rows
