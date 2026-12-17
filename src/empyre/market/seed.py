"""Seed the Market shop (handbook/todo/market.md).

Prices come from player.RESOURCES (one source with market.py). Stock comes from empyre.json under ``market.seed``, with code
defaults. The shop is unowned and trades through ``trade.counterparty`` (default barbarians_bank). A rerun finds each row and
changes nothing.
Items carry no key: a key is menu UI, not shared item data.
"""

import json
from pathlib import Path

from .. import player, trade_config

MARKET = "market"
MARKET_ACCOUNT = "barbarians_bank"
CONFIG_FILE = "empyre.json"


def bank_account() -> str:
    """The Market shop's configured counterparty account, defaulting to barbarians_bank."""
    return trade_config.counterparty()

# Shop-stocked items. Land is not an item (it stays in market.py). Realtor
# offers share the market Shop, but remain off the Market menu; their own menu
# uses the same contextual price rule as before.
RESOURCE_ITEMS = ("grain", "horses", "timber", "spices", "lumber")
REALTOR_TRADES = {
    "foundries": (2000, 2),
    "mills": (500, 2),
    "markets": (250, 2),
}
ITEMS = RESOURCE_ITEMS + tuple(REALTOR_TRADES)

DEFAULT_SEED = {
    "grain": player.RESOURCES["grain"]["default"],
    "horses": 100,
    "timber": 1000,
    "spices": 0,
    "lumber": 0,
    "foundries": player.MAXFOUNDRIES,
    "mills": player.MAXMILLS,
    "markets": player.MAXMARKETS,
}


def seed_stock(path=None) -> dict:
    """The market's stock per item, from ``market.seed`` in empyre.json. A missing key uses the code default."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    block = (cfg.get("market") or {}).get("seed") or {}
    return {name: int(block.get(name, DEFAULT_SEED[name])) for name in ITEMS}


def items_for_shop(config=None) -> dict:
    """The Market catalog and stock seed, including Realtor offers with scaled prices."""
    stock = seed_stock(config)
    items = {}
    for name in ITEMS:
        resource = player.RESOURCES[name]
        price = int(resource["price"])
        buyprice = resource.get("buyprice")
        if buyprice is None:
            base, _divisor = REALTOR_TRADES[name]
            buyprice = max(int(base) // 2, 1)
        items[name] = {"price": price, "buyprice": int(buyprice), "stock": stock[name]}
    return items


def create_market(args, config=None, conn=None) -> dict:
    """Create the market shop, its items and its stock, once, on the caller's connection. Owner null, on barbarians_bank.

    The shop and its town row are written by empyre.install.helpers.ensure_town_shop, and the items and stock by the
    generic bbsengine6 ensure_items: the same writers the install's market step uses, so there is one write path.
    """
    from bbsengine6 import database

    from .. import install as _install  # noqa: F401  (the install package owns the market's shop constants)
    from ..install.helpers import ensure_items, ensure_town_shop

    own = conn is None
    if own:
        # No session from the caller: take one, and commit it below. A caller's session is left to the caller.
        with database.connect(args, dbname=getattr(args, "databasename", None)) as own_conn:
            result = create_market(args, config=config, conn=own_conn)
            own_conn.commit()
        return result
    items = items_for_shop(config)
    ensure_town_shop(args, MARKET, "town", bank_account(), "market.main", conn=conn)
    ensure_items(args, conn, MARKET, items)
    return {"success": True, "message": f"{MARKET} ready", "stock": {name: spec["stock"] for name, spec in items.items()}}
