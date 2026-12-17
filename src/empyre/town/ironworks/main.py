"""Iron Works terminal adapter over the UI-neutral ``service`` API.

This module remains the stable ``ironworks.main`` runmodule entry point. Other
front ends should call :mod:`empyre.town.ironworks.service` directly instead of
importing terminal I/O from here.
"""

from __future__ import annotations

from bbsengine6 import io, member
from bbsengine6.help_keys import add_help_fragment, remove_help_fragment
from bbsengine6.io.inputstring import Completer

from ... import lib as libempyre
from . import service

SHOP = service.SHOP


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


# ---- item prompt ---------------------------------------------------------------

def _matches(text: str, items: list[dict]) -> list[str]:
    text = text.lower()
    return sorted({item["moniker"] for item in items if item["moniker"].lower().startswith(text)})


def resolve_item(text: str, items: list[dict]) -> str | None:
    """Resolve an exact item moniker first, then a prefix only if it is unique."""
    if not text:
        return None
    text = text.lower()
    for item in items:
        if item["moniker"].lower() == text:
            return item["moniker"]
    names = [item["moniker"] for item in items if item["moniker"].lower().startswith(text)]
    return names[0] if len(names) == 1 else None


def _needs_exact_prefix_confirmation(text: str, item: str, items: list[dict]) -> bool:
    """An exact name that prefixes another catalog item is selected, then confirmed explicitly."""
    exact = text.strip().lower()
    if exact != item.lower():
        return False
    return any(
        other.lower().startswith(exact) and other.lower() != exact
        for other in (candidate["moniker"] for candidate in items)
    )


def ambiguity_message(text: str, items: list[dict]) -> str:
    return f"Which item? {', '.join(_matches(text, items))}"


def get_matches(text: str, items: list[dict]) -> list[str]:
    return sorted(item["moniker"] for item in items) if not text else _matches(text, items)


def common_prefix(names: list[str]) -> str:
    if not names:
        return ""
    first, last = min(names), max(names)
    for index, (left, right) in enumerate(zip(first, last)):
        if left != right:
            return first[:index]
    return first[:min(len(first), len(last))]


class ItemPromptCompleter(Completer):
    """Tab completion for Shop items; the catalog is supplied by the service."""

    def __init__(self, items: list[dict]):
        super().__init__()
        self.items = items

    def get_matches(self, prefix: str, **kwargs) -> list[str]:
        return get_matches(prefix, self.items)

    def resolve(self, text: str) -> str | None:
        return resolve_item(text, self.items)


def inputshopitemname(args, pool=None, prompt: str = "Which item? "):
    """Prompt for an item; confirm exact monikers that also prefix another item."""
    items = open_items(args, pool=pool)
    text = io.inputstring(prompt, completer=ItemPromptCompleter(items)) or ""
    cleaned = text.strip()
    name = resolve_item(cleaned, items)
    if name is None and text.strip():
        io.echo(ambiguity_message(cleaned, items) if get_matches(cleaned, items)
                else f"no such item: {cleaned}", level="error")
        return None
    if name is not None and _needs_exact_prefix_confirmation(cleaned, name, items):
        if io.inputboolean(f"Did you mean '{name}'? [Y/N] ", "Y") is not True:
            io.echo("Cancelled.", level="info")
            return None
    return name


def open_items(args, pool=None) -> list[dict]:
    """The active Shop catalog, supplied by the UI-neutral service."""
    return service.catalog(args, pool=pool)


# ---- presentation --------------------------------------------------------------

def choice_letters(sysop: bool, owner: bool) -> str:
    letters = "BSL?"
    if sysop or owner:
        letters += "O"
    return letters + "X"


def confirm_sale(item: str, count: int, unit: int, total: int, direction: str) -> bool:
    verb = "buy" if direction == "buy" else "sell"
    io.echo(f"{{labelcolor}}{verb.capitalize()} {{valuecolor}}{count} {item}{{labelcolor}} at "
            f"{{valuecolor}}{unit}{{labelcolor}} each: total {{valuecolor}}{total}{{valuecolor}}.")
    answer = io.inputboolean("{promptcolor}Confirm? [{optioncolor}(Y)N{promptcolor}]", "N")
    return answer is True


def ask_count(prompt: str, **kwargs):
    count = io.inputinteger(prompt, 1, **kwargs)
    return None if count is None or count < 1 else count


def item_quote(args, item: str, direction: str, count: int, pool=None) -> dict:
    return service.quote(args, item, direction, count, pool=pool)


def read_owner(args, pool=None):
    return service.owner(args, pool=pool)


def read_inventory(args, pool=None) -> list[dict]:
    return service.inventory(args, pool=pool)


def read_ledger(args, limit: int = 50, pool=None) -> list[dict]:
    return service.ledger(args, limit=limit, pool=pool)


def _money(value) -> str:
    return "-" if value is None else f"{int(value):>8}"


def render_inventory(rows: list[dict]) -> list[str]:
    lines = ["Inventory:", f"  {'item':<14} {'count':>8} {'sell':>8} {'buy':>8}"]
    for row in rows:
        lines.append(f"  {row['itemmoniker']:<14} {int(row['count']):>8} "
                     f"{_money(row.get('price'))} {_money(row.get('buyprice'))}")
    if not rows:
        lines.append("  (no stock rows)")
    return lines


def render_list(rows: list[dict]) -> list[str]:
    lines = ["Stock:", f"  {'item':<14} {'price':>8} {'left':>8}"]
    for row in rows:
        lines.append(f"  {row['itemmoniker']:<14} {_money(row.get('price'))} {int(row['count']):>8}")
    if not rows:
        lines.append("  (nothing in stock)")
    return lines


def render_ledger(rows: list[dict]) -> list[str]:
    if not rows:
        return ["No transactions yet."]
    lines = ["Accounting log (newest first):"]
    for row in sorted(rows, key=lambda row: str(row.get("dateposted", "")), reverse=True):
        lines.append(f"  {str(row.get('dateposted', ''))[:19]}  {row.get('transactiontype', ''):<22}"
                     f" {int(row.get('amount', 0)):>8}  {row.get('description', '')}")
    return lines


def may_view(args, moniker: str, owner, **kwargs) -> bool:
    return member.checkflag(args, "SYSOP", moniker=moniker, **kwargs) is True or (
        owner is not None and owner == moniker
    )


def list_main(args, **kwargs) -> bool:
    """L for any player: show only Shop stock and sale prices."""
    player = kwargs.get("player")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    for line in render_list(read_inventory(args, pool=kwargs.get("pool"))):
        io.echo(line)
    return True


def info_main(args, **kwargs) -> bool:
    """Render owner-only inventory/accounting details; refuse before reading them."""
    player = kwargs.get("player")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    pool = kwargs.get("pool")
    owner = read_owner(args, pool=pool)
    if not may_view(args, player.moniker, owner, **kwargs):
        io.echo("Only a sysop or the owner of the Iron Works may view this.", level="error")
        return False
    for line in render_inventory(read_inventory(args, pool=pool)):
        io.echo(line)
    io.echo(f"Owner: {owner or 'none'}")
    for line in render_ledger(read_ledger(args, pool=pool)):
        io.echo(line)
    return True


def show_help(**_kw) -> None:
    io.echo("{/all}{f6}Welcome to the Iron Works.")
    io.echo("B buy  S sell  L list  ? or F1 help  (X) leave")


# ---- menu actions --------------------------------------------------------------

def _echo_result(result: dict) -> None:
    io.echo(result.get("message", "operation complete"),
            level="success" if result.get("success") else "error")


def _buy(args, player, pool):
    item = inputshopitemname(args, pool=pool, prompt="Buy which item? ")
    if item is None:
        return
    count = ask_count(f"{{promptcolor}}How many {item}? {{inputcolor}}")
    if count is None:
        io.echo("Nothing bought.", level="info")
        return
    quote = item_quote(args, item, "buy", count, pool=pool)
    if quote.get("success") is False:
        _echo_result(quote)
        return
    if not confirm_sale(item, count, quote["unit"], quote["total"], "buy"):
        io.echo("Cancelled. Nothing was bought.", level="info")
        return
    _echo_result(service.buy(args, player.moniker, item, count, quote["unit"], pool=pool, player=player))


def _sell(args, player, pool):
    item = inputshopitemname(args, pool=pool, prompt="Sell which item? ")
    if item is None:
        return
    count = ask_count(f"{{promptcolor}}How many {{valuecolor}}{item}{{promptcolor}} to sell? {{inputcolor}}")
    if count is None:
        io.echo("Nothing sold.", level="info")
        return
    quote = item_quote(args, item, "sell", count, pool=pool)
    if quote.get("success") is False:
        _echo_result(quote)
        return
    if not confirm_sale(item, count, quote["unit"], quote["total"], "sell"):
        io.echo("Cancelled. Nothing was sold.", level="info")
        return
    _echo_result(service.sell(args, player.moniker, item, count, quote["unit"], pool=pool, player=player))


OFFICE_MODULE = "shop.office"
OFFICE_PACKAGE = "bbsengine6"


def run_office(args, *, player, pool) -> bool:
    """Run the generic Shop Office with Building ownership synchronized."""
    result = libempyre.runmodule(
        args, OFFICE_MODULE, packagename=OFFICE_PACKAGE, pool=pool, player=player, shop=SHOP,
        owner_sync=lambda conn, shop, owner: service.building_service.sync_shop_owner(args, conn, shop, owner),
    )
    if result is True:
        return True
    reason = libempyre.refusal_reason(args, OFFICE_MODULE, packagename=OFFICE_PACKAGE) or "failed"
    io.echo(libempyre.refusal_message(f"{OFFICE_PACKAGE}.{OFFICE_MODULE}", reason), level="error")
    return False


def run_loop(args, player, sysop: bool, owner: bool, pool=None) -> None:
    letters = choice_letters(sysop=sysop, owner=owner)
    add_help_fragment()
    try:
        _shop_loop(args, player, letters, pool)
    finally:
        remove_help_fragment()


def _shop_loop(args, player, letters, pool):
    while True:
        prompt_letters = letters.replace("X", "(X)")
        choice = io.inputchoice(
            f"{{promptcolor}}ironworks [{{optioncolor}}{prompt_letters}{{promptcolor}}]: {{inputcolor}}",
            letters, "X", help=show_help,
        )
        if choice in (None, "", "X"):
            return
        if choice == "?":
            io.echo("Help")
            show_help()
        elif choice == "B":
            io.echo("Buy")
            _buy(args, player, pool)
        elif choice == "S":
            io.echo("Sell")
            _sell(args, player, pool)
        elif choice == "O":
            io.echo("Ironworks Office")
            run_office(args, player=player, pool=pool)
        elif choice == "L":
            io.echo("Stock")
            list_main(args, player=player, pool=pool)


def main(args, **kwargs):
    player = kwargs.get("player")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    sysop = member.checkflag(args, "SYSOP", **kwargs) is True
    owner = read_owner(args, pool=kwargs.get("pool"))
    run_loop(args, player, sysop=sysop, owner=(owner is not None and owner == player.moniker),
             pool=kwargs.get("pool"))
    return True
