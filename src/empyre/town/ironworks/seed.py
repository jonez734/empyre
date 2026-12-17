"""Seed the Iron Works items at install (handbook/todo/ironworks-data-driven.md).

Config (zoid6.json ironworks.items) seeds the database, keyed by item name. It is read only by the install. Once an item
row exists, the database value wins and a rerun leaves it alone. Nothing here names an item: the items are whatever
config lists. An item with no price is refused, since there is nothing sensible to guess.
"""

import json
from pathlib import Path

DEFAULT_BUY_RATIO = 0.5


def _zoid6_json_path() -> str:
    from zoid6.api.handler import get_bundled_config_path

    return get_bundled_config_path()


def _block(source=None) -> dict:
    """The ``ironworks`` section of zoid6.json. A missing file or section is empty; the seed then has no items."""
    try:
        cfg = json.loads(Path(source or _zoid6_json_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError, AttributeError, ImportError):
        return {}
    block = cfg.get("ironworks", {})
    return block if isinstance(block, dict) else {}


def _buy_ratio(block: dict) -> float:
    try:
        ratio = float(block.get("buy_ratio", DEFAULT_BUY_RATIO))
    except (TypeError, ValueError):
        return DEFAULT_BUY_RATIO
    return ratio if 0 < ratio < 1 else DEFAULT_BUY_RATIO


def seed_items(source=None) -> dict:
    """The items config names, each with price, buyprice, and stock. Items carry no key: a key is menu UI."""
    block = _block(source)
    ratio = _buy_ratio(block)
    raw = block.get("items", {})
    if not isinstance(raw, dict):
        return {}
    out = {}
    for name in sorted(raw):
        spec = raw[name] or {}
        if spec.get("price") is None:
            raise ValueError(f"ironworks item {name!r} has no price in config")
        price = int(spec["price"])
        buyprice = int(spec["buyprice"]) if spec.get("buyprice") is not None else int(price * ratio)
        out[name] = {
            "price": price,
            "buyprice": buyprice,
            "stock": max(int(spec.get("stock", 0) or 0), 0),
        }
    return out


def write_items(conn, items: dict, *, args=None, shop: str = "ironworks") -> None:
    """Seed each Shop item/stock row through the shared Shop writer. Existing rows remain unchanged."""
    from bbsengine6.shop.items import ensure_items

    ensure_items(args, conn, shop, items)


def counterparty(source=None) -> str:
    """The bank account the Iron Works trades against: ironworks.counterparty in zoid6.json, default ironworks_bank."""
    value = _block(source).get("counterparty")
    return value if isinstance(value, str) and value else "ironworks_bank"


def fee_percent(source=None) -> float:
    """The Iron Works' trading fee in percent: ironworks.fee_percent in zoid6.json. The Iron Works charges none by default."""
    value = _block(source).get("fee_percent")
    if value is None:
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
