"""Seed the barbarian `market` shop (handbook/todo/market.md).

Prices come from player.RESOURCES (one source with market.py). Stock comes from empyre.json under ``market.seed``, with code
defaults. The shop is unowned and trades through the barbarians' account. A rerun finds each row and changes nothing.
Hotkeys are unique across all shops: cannons hold 1 and cannonballs 0, so the market's items take 2 to 6.
"""

import json
from pathlib import Path

from bbsengine6 import database

from .. import player

MARKET = "market"
MARKET_ACCOUNT = "barbarians_bank"
CONFIG_FILE = "empyre.json"

# Items in the order they are listed, with their unused hotkeys. Land is not an item (it stays in market.py).
ITEM_HOTKEYS = {"grain": "2", "horses": "3", "timber": "4", "spices": "5", "lumber": "6"}

DEFAULT_SEED = {"grain": player.RESOURCES["grain"]["default"], "horses": 100, "timber": 1000, "spices": 0, "lumber": 0}


def seed_stock(path=None) -> dict:
    """The market's stock per item, from ``market.seed`` in empyre.json. A missing key uses the code default."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    block = (cfg.get("market") or {}).get("seed") or {}
    return {name: int(block.get(name, DEFAULT_SEED[name])) for name in ITEM_HOTKEYS}


def create_market(args, config=None, conn=None) -> dict:
    """Create the market shop, its items and its stock, once. Owner null, on barbarians_bank."""
    stock = seed_stock(config)
    from ..bank_install import _shared
    with _shared(args, None, conn) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "insert into shop.__shop (moniker, bankaccount, ownermoniker, status, modulepath, dateupdated) "
                "values (%s, %s, null, 'open', 'market', now()) on conflict (moniker) do nothing",
                (MARKET, MARKET_ACCOUNT),
            )
            for name, hotkey in ITEM_HOTKEYS.items():
                res = player.RESOURCES[name]
                cur.execute(
                    "insert into shop.__shop_item (moniker, status, dateupdated, modulepath, price, buyprice, hotkey) "
                    "values (%s, 'open', now(), 'market', %s, %s, %s) on conflict (moniker) do nothing",
                    (name, res["price"], res["buyprice"], hotkey),
                )
                cur.execute(
                    "insert into shop.__shop_storage (shopmoniker, itemmoniker, count, dateupdated, modulepath) "
                    "values (%s, %s, %s, now(), 'market') on conflict (shopmoniker, itemmoniker) do nothing",
                    (MARKET, name, stock[name]),
                )
    return {"success": True, "message": f"{MARKET} ready", "stock": stock}
