"""The Iron Works item prompt: tab completion and resolution of an item name or hotkey.

Modelled on casino's action completion (casino/client/action_input.py). An item is chosen by its hotkey (one hex
digit), its exact name, or a unique prefix of its name, tried in that order. Items come from the caller (the open
rows of empyre.__shop_item), so nothing here names an item.
"""

from __future__ import annotations

from bbsengine6 import io
from bbsengine6.io.inputstring import Completer


def _matches(text: str, items: list[dict]) -> list[str]:
    """Names of the items that start with ``text`` (case-insensitive), or whose hotkey equals it."""
    t = text.lower()
    out = {i["moniker"] for i in items if i["moniker"].lower().startswith(t)}
    out |= {i["moniker"] for i in items if t and str(i.get("hotkey") or "").lower() == t}
    return sorted(out)


def resolve(text: str, items: list[dict]) -> str | None:
    """The item the text names, or None. An exact hotkey, then an exact name, then a unique prefix. An ambiguous prefix
    selects nothing (see ambiguity_message)."""
    if not text:
        return None
    t = text.lower()
    for i in items:
        if str(i.get("hotkey") or "").lower() == t:
            return i["moniker"]
    for i in items:
        if i["moniker"].lower() == t:
            return i["moniker"]
    names = [i["moniker"] for i in items if i["moniker"].lower().startswith(t)]
    if len(names) == 1:
        return names[0]
    return None


def ambiguity_message(text: str, items: list[dict]) -> str:
    """The options a prefix could mean, for the "which item?" reply."""
    options = ", ".join(_matches(text, items))
    return f"Which item? {options}"


def get_matches(text: str, items: list[dict]) -> list[str]:
    """Every item the text could complete to. With no text, every item."""
    if not text:
        return sorted(i["moniker"] for i in items)
    return _matches(text, items)


def common_prefix(names: list[str]) -> str:
    """The longest prefix every name shares: what a first tab fills in."""
    if not names:
        return ""
    first = min(names)
    last = max(names)
    n = 0
    for a, b in zip(first, last):
        if a != b:
            break
        n += 1
    return first[:n]


class ItemPromptCompleter(Completer):
    """Tab completion for the item prompt. ``items`` are the open items (dicts with moniker and hotkey)."""

    def __init__(self, items: list[dict]):
        super().__init__()
        self.items = items

    def get_matches(self, prefix: str, **kwargs) -> list[str]:
        return get_matches(prefix, self.items)

    def resolve(self, text: str) -> str | None:
        return resolve(text, self.items)


def open_items(args, pool=None) -> list[dict]:
    """The open items of the shop, from empyre.__shop_item. The database is the source of the item list."""
    from bbsengine6 import database

    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute(
                "select moniker, hotkey, price, buyprice, modulepath from empyre.__shop_item "
                "where status = 'open' order by moniker"
            )
            return cur.fetchall()


def inputshopitemname(args, pool=None, prompt: str = "Which item? "):
    """Ask for an item by name or hotkey, with tab completion. Returns the item's moniker, or None."""
    items = open_items(args, pool=pool)
    text = io.inputstring(prompt, completer=ItemPromptCompleter(items)) or ""
    name = resolve(text.strip(), items)
    if name is None and text.strip():
        io.echo(ambiguity_message(text.strip(), items) if get_matches(text.strip(), items)
                else f"no such item: {text.strip()}", level="error")
    return name
