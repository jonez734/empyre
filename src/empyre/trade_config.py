"""Trade config: the counterparty account and the fee for trade() and the shops (handbook/todo/trade-06-config.md).

Read from zoid6.json under "trade". A missing key falls back: the counterparty to barbarians_bank, the fee to None (so
the caller uses the trade_fee argument, kept for one release).
"""

import json
from pathlib import Path

DEFAULT_COUNTERPARTY = "barbarians_bank"


def _zoid6_path() -> str:
    """The bundled zoid6.json, found by package path (the same place the bank allocation is read from)."""
    from zoid6.api.handler import get_bundled_config_path
    return get_bundled_config_path()


def _block(source=None) -> dict:
    try:
        path = Path(source or _zoid6_path())
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError, ImportError):
        return {}
    block = cfg.get("trade", {})
    return block if isinstance(block, dict) else {}


def counterparty(source=None) -> str:
    value = _block(source).get("counterparty")
    return value if isinstance(value, str) and value else DEFAULT_COUNTERPARTY


def fee_percent(source=None):
    value = _block(source).get("fee_percent")
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
