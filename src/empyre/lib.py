import importlib
import argparse
from datetime import datetime

import dateutil.tz
from enum import Enum

from bbsengine6 import io, member, database, util, module, listbox, bank, bottombar

from . import player as libplayer
from .dice import fraction


def get_player_coins(args, player) -> int:
    """Get coins from bank, fallback to cached player.coins."""
    try:
        bank_service = bank.BankService(args)
        return bank_service.get_balance(player.moniker)
    except Exception:
        return getattr(player, "coins", 0)


def sync_player_coins(args, player) -> None:
    """Sync player.coins from bank balance."""
    try:
        bank_service = bank.BankService(args)
        player.coins = bank_service.get_balance(player.moniker)
    except Exception:
        pass


def bank_transact(call) -> bool:
    """Run one bank call (a zero-argument callable returning the bank's result dict).

    True when the bank accepted it. A refusal, or an exception, is shown to the player and returns False, so the caller
    can leave its own state alone. Every coin-changing call should go through this and check the result first.
    """
    try:
        result = call()
    except Exception as exc:
        io.echo(f"{{var:labelcolor}}Bank transaction failed: {{var:valuecolor}}{exc}", level="error")
        return False
    if isinstance(result, dict) and not result.get("success", False):
        io.echo(f"{{var:labelcolor}}Bank transaction failed: {{var:valuecolor}}{result.get('message', 'unknown error')}", level="error")
        return False
    return True


class ShipKind(str, Enum):
    PASSENGER = "passenger"
    CARGO = "cargo"


MODULENAME = "empyre"
PACKAGENAME = "empyre"
# SHIPSPERSHIPYARD:int = 10
# HORSESPERSTABLE:int = 50
# SOLDIERSPERNOBLE:int = 20
# SOLDIERS:int = 40
# TAXRATE:int = 15
# COINS:int = 250000
# LAND:int = 5000
# MAXLAND:int = 2500000
# SERFS:int = 2000
# GRAIN:int = 20000
# MAXFOUNDRIES:int = 400
# MAXMARKETS:int = 500
# MAXMILLS:int = 500
# MAXCOINS:int = 1000000
# MAXSHIPYARDS:int = 10


class Weather(Enum):
    POOR: int = 1
    ARID: int = 2
    RAIN: int = 3
    AVERAGE: int = 4
    LONGSUMMER: int = 5
    FANTASTIC: int = 6

    @classmethod
    def display(self, val: int):
        if val == self.POOR:
            io.echo(":desert: Poor Weather. No Rain. Locusts Migrate")
        elif val == self.ARID:
            io.echo(":cactus: Early Frosts. Arid Conditions")
        elif val == self.RAIN:
            io.echo(":thunder-cloud-and-rain: Flash Floods. Too Much Rain")
        elif val == self.AVERAGE:
            io.echo("Average Weather. Good Year")
        elif val == self.LONGSUMMER:
            io.echo("Fine Weather. Long Summer")
        elif val == self.FANTASTIC:
            io.echo(":sun: Fantastic Weather! Great Year!")


class Island(object):
    def __init__(self, args):
        self.args = args
        self.playermoniker: str = None
        self.membermoniker: str = None
        self.trees: int = 500


class Colony(object):
    def __init__(self, args):
        self.args = args


# Bottombar fragments. Each is an object with render() (and init()/shutdown() when it needs them), registered
# with bbsengine6.bottombar. A fragment holds the player and args it renders from, so the bar reads state from
# the fragment, not from module globals. See bbsengine6/handbook/specs/bottombar.md ("Object fragments").
# @since 20260604
_empyre_registry = bottombar.FragmentRegistry(name="empyre")


class EmpyreTurnsFragment:
    """How many turns remain today."""

    def __init__(self) -> None:
        self.player = None

    def render(self, **kwargs) -> str:
        if self.player is None:
            return ""
        if self.player.turncount >= libplayer.TURNSPERDAY:
            self.player.turncount = libplayer.TURNSPERDAY
        turnremain = libplayer.TURNSPERDAY - self.player.turncount
        return util.pluralize(turnremain, "turn remains", "turns remain")


class EmpyrePlayerFragment:
    """The player's moniker, starred when unsaved changes are pending."""

    def __init__(self) -> None:
        self.player = None

    def render(self, **kwargs) -> str:
        if self.player is None:
            return ""
        isdirty = "*" if self.player.isdirty() is True else ""
        return f"{isdirty}{self.player.moniker}"


class EmpyreCoinsFragment:
    """The player's coins, with a debug marker when args.debug is set."""

    def __init__(self) -> None:
        self.player = None
        self.args = None

    def render(self, **kwargs) -> str:
        if self.player is None:
            return ""
        coinres = self.player.getresource("coins")
        coinres["emoji"] = ""
        debug = " | debug" if self.args is not None and self.args.debug is True else ""
        return f"{util.pluralize(self.player.coins, **coinres)}{debug}"


class EmpyreBottombarFragments:
    """Owns empyre's three fragments and registers them with bbsengine6.bottombar.

    set_context() gives every fragment the current player and args. register() adds the objects to the
    default registry; unregister() removes them, which calls each fragment's shutdown() if it has one.
    """

    def __init__(self) -> None:
        self.turns = EmpyreTurnsFragment()
        self.player = EmpyrePlayerFragment()
        self.coins = EmpyreCoinsFragment()
        self._registered: list = []

    def items(self) -> list:
        return [self.turns, self.player, self.coins]

    def set_context(self, *, args=None, player=None, pool=None) -> None:
        for item in self.items():
            item.player = player
            if hasattr(item, "args"):
                item.args = args

    def register(self) -> None:
        for item in self.items():
            if item not in self._registered:
                bottombar.register_bottombar_fragment(item)
                self._registered.append(item)

    def unregister(self) -> None:
        for item in self._registered:
            bottombar.unregister_bottombar_fragment(item)
        self._registered.clear()


_fragments = EmpyreBottombarFragments()

# Back-compat names. main.py, init(), and existing tests use these; they forward to the fragment objects.
_empyre_fragments = _fragments._registered
_current_args = None
_current_player = None


def _register_empyre_fragments() -> None:
    _fragments.register()


def _unregister_empyre_fragments() -> None:
    _fragments.unregister()


def generatename(args):
    # @see http://donjon.bin.sh/fantasy/name/#type=me;me=english_male @ty ryan
    namelist = (
        "Richye",
        "Gerey",
        "Andrew",
        "Ryany",
        "Mathye",
        "Burne",
        "Enryn",
        "Andes",
        "Piersym",
        "Jordye",
        "Vyncis",
        "Gery",
        "Aryn",
        "Hone",
        "Sharcey",
        "Kater",
        "Erix",
        "Abell",
        "Wene",
        "Noke",
        "Jane",
        "Folcey",
        "Abel",
        "Bilia",
        "Cilia",
        "Joycie",
        "Vyncis_Potte",
        "Berny",
        "Warder_Eyder",
        "Lesym_Nery",
        "Rarder",
        "Warder_Righte",
        "Drichye_Nyne",
        "Rancent",
        "Ralphye",
        "Gilew_Drete",
        "Elean_Flynsor",
        "Rix",
        "Sarrey",
        "Sabil",
        "Joycie Arron",
        "Bridget",
        "Elen",
        "Jane",
        "Kathel",
        "Icell",
    )
    return namelist[fraction(len(namelist))]


def newsentry(
    args: object, message: str, player: object = None, otherplayer: object = None
):
    """Write one row to empyre.__newsentry for the player. Restored from before 22b7271, which removed it by mistake."""
    ne = {}
    ne["message"] = message
    ne["playermoniker"] = player.moniker
    ne["membermoniker"] = player.membermoniker
    ne["datecreated"] = datetime.now(dateutil.tz.tzlocal())
    if args.debug is True:
        io.echo(f"{ne=}", level="debug")
    # The insert needs the connection pool. It comes from the player (set in play), so newsentry passes it on.
    pool = getattr(player, "pool", None)
    neid = database.insert(args, "empyre.__newsentry", ne, returnid=True, commit=True, pool=pool)
    if args.debug is True:
        io.echo(f"{neid=}", level="debug")
    # The same news also goes to empyre:news, one message per subscriber (see global_channel).
    from . import global_channel

    global_channel.publish_news(message, args=args, pool=getattr(player, "pool", None))
    return


def setbottombar(args, buf, **kwargs) -> None:
    global _current_args, _current_player
    player = kwargs.get("player", None)
    pool = kwargs.get("pool", None)
    # Stash on the per-package registry and on the legacy module globals
    # so any code that still reads `_current_player` / `_current_args`
    # continues to work.
    _empyre_registry.set_context(args=args, player=player, pool=pool)
    _fragments.set_context(args=args, player=player, pool=pool)
    _current_args = args
    _current_player = player
    # Forward args/pool to bbsengine6.bottombar so the centralized shim
    # can stash them on the default registry and downstream subsystems
    # (notably bbsengine6.notify) can resolve their database connection
    # from args.databasename rather than falling back to the
    # BBSENGINE6_DBNAME env var.
    return bottombar.setbottombar(args, buf, player=player, pool=pool)


def _refusal_text(result) -> str:
    """The message trade() has always shown for a refusal. A bank refusal keeps its "Bank transaction failed" wording."""
    message = result.get("message", "unknown error")
    if result.get("bank"):
        return f"{{var:labelcolor}}Bank transaction failed: {{var:valuecolor}}{message}"
    return f"{{var:labelcolor}}{message}"


def _save_trade_player(player, shopmoniker=None):
    """Shop trades persist their item and bank legs atomically; merge later local adjustments instead of replacing all JSON."""
    if shopmoniker == "market":
        save_merge = getattr(player, "save_merge", None)
        if callable(save_merge):
            return save_merge()
    return player.save()


def _transact_on_player(args, player, name, quantity, direction, price, trade_fee, bank_service, kwargs,
                        *, shopmoniker=None, market_base=None, market_divisor=None, pool=None):
    """Run one buy or sell through trade_core. The player's stock is changed in memory; the bank is the counterparty
    account trade.counterparty (default: the barbarians). Returns the core's result."""
    if shopmoniker == "market":
        from .market.transaction import transact as market_transact

        result = market_transact(
            args,
            player,
            name,
            quantity,
            direction,
            price,
            base_price=market_base,
            divisor=market_divisor,
            pool=pool,
        )
        if "holding" in result:
            player.setresourcevalue(name, result["holding"], allow_new=True)
        player.setresourcevalue("coins", bank_service.get_balance(player.moniker))
        return result

    from . import trade_core
    # trade() moves only the player's side today (no counterparty leg), so the characterised behaviour is preserved.
    # trade.counterparty is read by the shops (trade-05); it is wired here once the characterisation allows it.
    counterparty = None
    fee_percent = _trade_fee_percent(args)
    before = int(getattr(player, name))
    result = trade_core.transact(
        None,
        args,
        moniker=player.moniker,
        item=name,
        count=quantity,
        direction=direction,
        price=price,
        fee_percent=fee_percent,
        counterparty=counterparty,
        stock=trade_core.ObjectResourceStock(player, name),
        coins=int(player.coins),
    )
    if not result["success"]:
        setattr(player, name, before)
        return result
    player.coins = bank_service.get_balance(player.moniker)
    player.save()
    return result


DEFAULT_TRADE_COUNTERPARTY = "barbarians_bank"


def _trade_counterparty(args) -> str:
    """trade.counterparty from zoid6.json, default barbarians_bank."""
    from . import trade_config
    return trade_config.counterparty()


def _trade_fee_percent(args):
    """trade.fee_percent from zoid6.json; falls back to the trade_fee argument for one release."""
    from . import trade_config
    configured = trade_config.fee_percent()
    if configured is not None:
        return configured
    return getattr(args, "trade_fee", 0) or 0


def trade(args, player: object, name: str, *, shopmoniker=None, market_base=None, market_divisor=None,
          pool=None, **kwargs: dict):
    price = kwargs.get("price", None)
    plural = kwargs.get("plural", name)
    io.echo(f"empyre.lib.trade.100: {price=} {player.coins=}", level="debug")

    trade_fee = getattr(args, "trade_fee", 0) or 0
    bank_service = bank.BankService(args)
    if price is None:
        io.echo("this item is not for sale.")
        return None

    morecoinsres = player.getresource(
        "coins", singular="more coin", plural="more coins"
    )
    coinres = player.getresource("coins")
    counterparty_label = "The market" if shopmoniker == "market" else "The barbarians"

    if price > player.coins:
        io.echo(
            f"{{labelcolor}}You need {{valuecolor}}{util.pluralize(price - player.coins, **morecoinsres)}{{labelcolor}} to purchase {{valuecolor}}{plural}{{/all}}"
        )


    done = False
    while not done:
        player.adjust()
        _save_trade_player(player, shopmoniker=shopmoniker)
        setbottombar(args, f"trade: {plural}", player=player)

        # currentvalue = getattr(player, attr)
        # prompt = "You have {reverse}%s{/reverse} and {reverse}%s{/reverse}{F6}" % (pluralize(currentvalue, singular, plural), pluralize(player.coins, "coin", "coins"))

        resource = player.getresource(name)
        if resource is None:
            io.echo(f"resource {name} not found.", level="error")
            return
        value = resource.get("value", resource.get("default"))
        prompt = f"{{labelcolor}}You have {{valuecolor}}{util.pluralize(value, **resource)}{{labelcolor}} and {{valuecolor}}{util.pluralize(player.coins, 'coin', 'coins', emoji=':moneybag:')}{{F6}}{{promptcolor}}{name}: {{optioncolor}}[B]{{labelcolor}}uy {{optioncolor}}[S]{{labelcolor}}ell {{optioncolor}}(C){{labelcolor}}ontinue"
        choices = "BSCYE"
        if member.checkflag(args, "SYSOP", **kwargs) is True:
            prompt += " {optioncolor}[E]{/all}dit"
            choices += "E"

        prompt += " {optioncolor}[Y]{/all}our stats"
        choices += "Y"

        prompt += ": "
        kwargs.pop("default", None)
        ch = io.inputchar(prompt, choices, "C", **kwargs)
        if ch == "":
            io.echo("{/all}")
        elif ch == "E":
            io.echo("Edit")
            newvalue = io.inputinteger(
                f"{{promptcolor}}{name}: {{inputcolor}}", value, **kwargs
            )
            io.echo("{/all}")
            if newvalue is None:
                # No answer (Enter or a cancelled prompt): keep the value as it is.
                continue
            if newvalue < 0:
                newvalue = 0
            if name not in player.resources:
                io.echo(f"invalid resource: {name}", level="error")
                continue
            setattr(player, name, newvalue)
            io.echo(f"player.{name}={newvalue}{{/all}}", level="debug")
        elif ch == "C":
            io.echo("Continue")
            done = True
            break
        elif ch == "Y":
            io.echo("Your Stats")
            player.status()
            continue
        elif ch == "B":
            # The purchase is one transaction in trade_core: the stock and the coins move together or not at all.
            io.echo(
                f"Buy{{F6}}{counterparty_label} will sell their {name} to you for {{var:valuecolor}}{util.pluralize(price, **coinres)}{{/all}}{{var:labelcolor}} each."
            )
            quantity = io.inputinteger(
                f"{{var:promptcolor}}buy how many?: {{var:inputcolor}}", **kwargs
            )
            if quantity is None or quantity < 1:
                break
            if name not in player.resources:
                io.echo(f"invalid resource: {name}", level="error")
                continue
            result = _transact_on_player(
                args, player, name, quantity, "buy", price, trade_fee, bank_service, kwargs,
                shopmoniker=shopmoniker, market_base=market_base, market_divisor=market_divisor, pool=pool,
            )
            if not result["success"]:
                io.echo(_refusal_text(result), level="error")
                if result.get("price_changed") and result.get("unit") is not None:
                    price = int(result["unit"])
                    continue
                continue
            io.echo("Bought!")
            break
        elif ch == "S":
            io.echo(
                f"sell{{F6}}{{var:labelcolor}}{counterparty_label} will buy your {plural} for {{var:valuecolor}}{util.pluralize(price, **coinres)}{{var:labelcolor}} each."
            )
            quantity = io.inputinteger(
                f"{{promptcolor}}sell how many?: {{inputcolor}}", **kwargs
            )
            if quantity is None or quantity < 1:
                break
            if name not in player.resources:
                io.echo(f"invalid resource: {name}", level="error")
                continue
            result = _transact_on_player(
                args, player, name, quantity, "sell", price, trade_fee, bank_service, kwargs,
                shopmoniker=shopmoniker, market_base=market_base, market_divisor=market_divisor, pool=pool,
            )
            if not result["success"]:
                io.echo(_refusal_text(result), level="error")
                if result.get("price_changed") and result.get("unit") is not None:
                    price = int(result["unit"])
                    continue
                continue
            io.echo("Sold!", level="success")
            _save_trade_player(player, shopmoniker=shopmoniker)
            break

    player.adjust()
    _save_trade_player(player, shopmoniker=shopmoniker)
    return


class completeResourceName(object):
    def __init__(self, args, attrs):
        self.attrs = attrs

    # @log_exceptions
    def complete(self: object, text: str, state: int):
        vocab = []
        for a in self.attrs:
            vocab.append(a["name"])
        results = [x for x in vocab if x.startswith(text)] + [None]
        return results[state]


# @see https://stackoverflow.com/questions/15304522/how-can-i-make-my-program-properly-crash-when-using-the-cmd-python-module/15304735
def inputresourcename(
    args: object,
    prompt: str = "resource name: ",
    oldvalue: str = "",
    multiple: bool = False,
    verify=None,
    **kwargs,
):
    attrs = kwargs["attrs"] if "attrs" in kwargs else None
    completer = completeResourceName(args, attrs)
    return io.inputstring(
        prompt,
        oldvalue,
        opts=args,
        verify=verify,
        multiple=multiple,
        completer=completer,
        returnseq=False,
        **kwargs,
    )


class EmpyreResourceFilterFragment:
    """Temporary bottom-bar state for the Ship resource list filter."""

    def __init__(self, filtered: bool = True) -> None:
        self.filtered = filtered

    def render(self, **kwargs) -> str:
        return "F: shippable only" if self.filtered else "F: all resources"


def selectresource(args, title, resources, kind=None, **kwargs):
    class EmpyreResourceListboxItem(listbox.ListboxItem):
        def __init__(
            self, name: str, resource: dict, width: int, height: int = 1, **kwargs: dict
        ):
            kind = kwargs.get("kind")
            player = kwargs.get("player")
            ship = kwargs.get("ship")
            data = {"resource": resource}
            super().__init__(content=name, pk=name, data=data)
            self.height: int = height
            self.width: int = width
            self.resource: dict = resource
            player_qty = getattr(player, name, 0) if player else 0
            entry = ship.manifest.get(name, {}) if ship else {}
            ship_qty = entry if isinstance(entry, (int, float)) else entry.get("value", 0)
            self.shippable = resource.get("ship") is not None
            left: str = f"{self.pk}"
            if kind == "ship":
                right: str = f"{player_qty:>4n}/{ship_qty:>4n}"
            else:
                value = resource.get("value", player_qty)
                right = f"{value:>6n}" if isinstance(value, (int, float)) else f"{str(value):>6s}"
            rightlen: int = len(right)
            content_width = self.width - listbox.Listbox.BORDER_WIDTH_LEFT - listbox.Listbox.BORDER_WIDTH_RIGHT
            self.label: str = f"{left.ljust(max(0, content_width - rightlen))}{right}"
            self.content = self.label
            self.disabled = kind == "ship" and (not self.shippable or player_qty == 0)

    class EmpyreResourceListbox(listbox.Listbox):
        def __init__(
            self, args, title: str = "select resource", resources: dict = {}, **kwargs
        ):
            self.player = kwargs["player"] if "player" in kwargs else None
            self.ship = kwargs["ship"] if "ship" in kwargs else None
            # self.itemclass = kwargs["itemclass"] if "itemclass" in kwargs else None
            self.pagesize: int = 10
            self.terminalwidth: str = io.terminal.width()
            self.title: str = title
            self.resources: dict = resources
            self.kind = kwargs.get("kind")
            self.filter = self.kind == "ship"
            self.filter_fragment = None

            self.data = []
            for name, resource in self.resources.items():
                self.data.append(
                    EmpyreResourceListboxItem(
                        name,
                        resource,
                        width=self.terminalwidth,
                        player=self.player,
                        ship=self.ship,
                        kind=self.kind,
                    )
                )

            def visible_items():
                if self.filter:
                    return [item for item in self.data if item.shippable]
                return self.data

            def toggle_filter():
                self.filter = not self.filter
                self.title = (
                    f"{title} [shippable only; F shows all]"
                    if self.filter
                    else f"{title} [all resources; F filters]"
                )
                self.set_items(visible_items())
                if self.filter_fragment is not None:
                    self.filter_fragment.filtered = self.filter
                    bottombar.repaint()
                return listbox.ListboxResult("redraw")

            custom_keys = {"F": toggle_filter, "f": toggle_filter} if self.kind == "ship" else None
            self.title = (
                f"{title} [shippable only; F shows all]"
                if self.kind == "ship"
                else title
            )
            super().__init__(
                args,
                title=self.title,
                items=visible_items(),
                itemsperpage=self.pagesize,
                itemheight=1,
                custom_keys=custom_keys,
            )

    # Use the caller's title and context; load passes kind="ship" plus the
    # player/ship so the list contains only loadable resources and enables
    # entries the player can actually load.
    lb = EmpyreResourceListbox(args, title, resources, kind=kind, **kwargs)
    filter_fragment = EmpyreResourceFilterFragment(filtered=lb.filter) if kind == "ship" else None
    registered = False
    try:
        if filter_fragment is not None:
            lb.filter_fragment = filter_fragment
            bottombar.register_bottombar_fragment(filter_fragment)
            registered = True
            bottombar.repaint()
        return lb.run(f"{title}: ")
    finally:
        if registered:
            bottombar.unregister_bottombar_fragment(filter_fragment)
            bottombar.repaint()


def init(args, **kwargs):
    io.setvar("empyre.highlightcolor", "{highlightcolor}")
    _register_empyre_fragments()
    # Bed is used when it is reachable. --bed-disable skips the probe and forces the direct-database path.
    from empyre import bed_client

    if getattr(args, "bed_disable", False):
        args.bed_reachable = False
    else:
        args.bed_reachable = bool(bed_client.probe_bed(args))
    return True


# Every subcommand (empyre <name>). quests and instructions are reachable only by name: they are not default modules.
SUBCOMMANDS = (
    "market",
    "weather",
    "disaster",
    "harvest",
    "town",
    "combat",
    "shipyard",
    "dock",
    "investments",
    "endofturnreport",
    "history",
    "quests",
    "instructions",
    "ironworks",
)

# The modules a plain empyre run starts. Kept separate from SUBCOMMANDS so adding a subcommand does not change the
# default run.
DEFAULT_MODULES = (
    "market",
    "weather",
    "disaster",
    "harvest",
    "town",
    "combat",
    "shipyard",
    "dock",
    "investments",
    "endofturnreport",
)


def buildargs(args: argparse.Namespace | None = None, **kwargs: dict) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser("empyre")
    parser.add_argument("--verbose", action="store_true", dest="verbose")
    parser.add_argument("--debug", action="store_true", dest="debug")
    parser.add_argument(
        "--install",
        action="store_true",
        default=False,
        help=(
            "Run empyre's database setup, then exit. Requires a superuser connection. "
            "Run once per install as a superuser; the objects end up owned by zoid6. "
            "The game does not run this."
        ),
    )
    parser.add_argument(
        "--startup",
        action="store_true",
        default=False,
        help="Check empyre's database objects are installed and correct, then exit (0 ok, 1 failed).",
    )

    # Bed connection flags (defaults match bed's own bedping, so a local bed daemon needs no flags).
    parser.add_argument("--bed-host", default="localhost", dest="bed_host", help="bed host (default: localhost)")
    parser.add_argument("--bed-port", type=int, default=8765, dest="bed_port", help="bed port (default: 8765)")
    parser.add_argument("--bed-path", default="/", dest="bed_path", help="bed WebSocket path (default: /)")
    parser.add_argument(
        "--bed-probe-timeout", type=float, default=0.25, dest="bed_probe_timeout",
        help="seconds to wait for the bed probe (default: 0.25)",
    )
    parser.add_argument(
        "--bed-call-timeout", type=float, default=5.0, dest="bed_call_timeout",
        help="seconds to wait for a bed call (default: 5.0)",
    )
    parser.add_argument(
        "--bed-disable", action="store_true", dest="bed_disable",
        help="skip bed and use the direct database path",
    )
    parser.add_argument(
        "--modules",
        nargs="+",
        default=DEFAULT_MODULES,
        dest="modules",
        help="Modules to run (default: all modules)",
    )

    defaults = {
        "databasename": "zoid6",
        "databasehost": "localhost",
        "databaseuser": None,
        "databaseport": 5432,
        "databasepassword": None,
        "trade_fee": 0,
    }
    parser.add_argument(
        "--trade-fee",
        type=int,
        default=0,
        dest="trade_fee",
        help="Transaction fee percentage on trades (default: 0)",
    )
    database.buildargs(parser, defaults, suppress=False)

    subparsers = parser.add_subparsers(dest="_subparser", help="Available subcommands")

    for modname in SUBCOMMANDS:
        sp = subparsers.add_parser(modname, help=f"Run the {modname} module")
        x = f"{PACKAGENAME}.{modname}"
        mod = __import__(x, fromlist=["buildargs"])
        mod.buildargs(None, subparser=sp)

    return parser


def checkmodule(args, modulename: str, **kwargs: dict):
    x: str = f"{PACKAGENAME}.{modulename}"
    # bbsengine6 module.check() lets an import error escape for an unknown module. Answer False for a module
    # that is not importable, so callers such as runmodule() get the documented boolean.
    if not module.is_importable(x):
        return False
    return module.check(args, x, **kwargs)


def _check_reason(args, modulename: str, **kwargs) -> str:
    """Why checkmodule refused a module: "not-installed", "bad-signature", or "no-access"."""
    x: str = f"{PACKAGENAME}.{modulename}"
    try:
        m = importlib.import_module(x)
    except Exception:
        return "not-installed"
    try:
        from bbsengine6.module import check_signature, _stub_init, _stub_access, _stub_buildargs, _stub_main
    except ImportError:
        return "bad-signature"
    for name, stub in (("init", _stub_init), ("access", _stub_access), ("buildargs", _stub_buildargs), ("main", _stub_main)):
        fn = getattr(m, name, None)
        if fn is not None and callable(fn):
            try:
                check_signature(fn, stub, name=name)
            except TypeError:
                return "bad-signature"
    return "no-access"


def refusal_reason(args, modulename: str, **kwargs) -> str | None:
    """None when the module may run; otherwise the reason it cannot."""
    if checkmodule(args, modulename, **kwargs) is True:
        return None
    return _check_reason(args, modulename, **kwargs)


_REFUSAL_TEXT = {
    "no-access": "{module}: not permitted. This command is not open to your account.",
    "not-installed": "{module}: not installed on this system. Ask the sysop to check the module.",
    "bad-signature": "{module}: out of date. Its entry points do not match the module contract.",
    "failed": "{module}: stopped with an error. See the log for details.",
}


def refusal_message(modulename: str, reason: str) -> str:
    """The operator-facing text for a reason, naming the module."""
    return _REFUSAL_TEXT.get(reason, _REFUSAL_TEXT["failed"]).format(module=modulename)


def runmodule(args, modulename: str, *, packagename=PACKAGENAME, **kwargs: dict):
    x: str = f"{packagename}.{modulename}"

    # Debug names only: the keyword names, never their values (conn and pool are objects, not text).
    io.echo(f"empyre.lib.runmodule.120: {x=} {modulename=} keys={sorted(kwargs)}", level="debug")

    # An unimportable module is refused here, as a boolean. Every other check (registration, signature, access) is
    # made once, by module.run, so the registration line is not printed twice.
    if not module.is_importable(x):
        return False

    return module.run(args, x, **kwargs)
