"""Buildings: the config and rules shared by every building kind (handbook/todo/sawmill.md).

Each value is read from empyre.json with a code default, key by key, so a partial config still works. The sawmill is the
first kind; its recipe, cap and the seed's credit amount come from here, not from literals in the callers.
"""

from pathlib import Path

CONFIG_FILE = "empyre.json"

DEFAULT_CREDIT_TO_COIN_RATE: int = 3
DEFAULT_BUILDING_SEED_CREDITS: int = 3333
DEFAULT_SAWMILL = {"input": {"timber": 2}, "output": {"lumber": 1}, "cap_per_owner_per_island": 1}


def _load(path=None) -> dict:
    from bbsengine6.config import load_json_file

    return load_json_file(Path(path or CONFIG_FILE))


def _bank(path=None) -> dict:
    from bbsengine6.config import get_section

    return get_section(_load(path), "bank")


def _int(raw, default: int) -> int:
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


def credit_to_coin_rate(path=None) -> int:
    """Coins a credit becomes when a building is seeded, from ``bank.credit_to_coin_rate`` (default 3)."""
    return _int(_bank(path).get("credit_to_coin_rate", DEFAULT_CREDIT_TO_COIN_RATE), DEFAULT_CREDIT_TO_COIN_RATE)


def building_seed_credits(path=None) -> int:
    """Credits debited from zoid6_bank to seed one building, from ``bank.building_seed_credits`` (default 3333)."""
    return _int(_bank(path).get("building_seed_credits", DEFAULT_BUILDING_SEED_CREDITS), DEFAULT_BUILDING_SEED_CREDITS)


def _kind_block(kind: str, path=None) -> dict:
    from bbsengine6.config import get_section

    defaults = {"sawmill": DEFAULT_SAWMILL}.get(kind, {})
    block = get_section(get_section(_load(path), "buildings"), kind) or {}
    return {**defaults, **block}


def recipe(kind: str, path=None) -> dict:
    """The input and output of one production step for a building kind (sawmill: 2 timber for 1 lumber)."""
    block = _kind_block(kind, path)
    return {"input": dict(block.get("input", {})), "output": dict(block.get("output", {}))}


def cap_per_owner_per_island(kind: str, path=None) -> int:
    """How many buildings of ``kind`` one owner may hold on one island (sawmill: 1)."""
    return _int(_kind_block(kind, path).get("cap_per_owner_per_island", 1), 1)


def can_build(existing: list, kind: str, owner, location: str, path=None):
    """None when ``owner`` may build a ``kind`` at ``location``; otherwise the refusal message.

    One building per owner per island, from ``cap_per_owner_per_island``. Only buildings with an owner count, and only those
    of the same kind at the same island. Mainland is uncapped for now. Nothing is destroyed: a refused build changes nothing.
    """
    if location == "mainland" or owner is None:
        return None
    cap = cap_per_owner_per_island(kind, path)
    held = sum(
        1
        for b in existing
        if b.get("kind") == kind
        and b.get("location") == location
        and b.get("ownermoniker") == owner
    )
    if held >= cap:
        return f"{owner} already has {held} {kind} on {location}; the limit is {cap} per island"
    return None


def owned_buildings(conn) -> list:
    """Every building row, as dicts the cap rule reads: kind, location, and owner. Works with a dict or tuple cursor."""
    with conn.cursor() as cur:
        cur.execute("select kind, location, ownermoniker from empyre.__building")
        rows = cur.fetchall()
    out = []
    for r in rows:
        if isinstance(r, dict):
            out.append({"kind": r["kind"], "location": r["location"], "ownermoniker": r["ownermoniker"]})
        else:
            out.append({"kind": r[0], "location": r[1], "ownermoniker": r[2]})
    return out
