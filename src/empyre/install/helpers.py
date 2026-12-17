"""Install helpers for empyre's shops: one town shop, and its items and stock.

Every write runs on the one connection the caller passes (CONN_POOL_PATTERN): the install is a single transaction, so
the caller commits once. bbsengine6 owns the generic rules (the account, the shared shop record); empyre owns the town
row (empyre.__shop) and the item lists. A write that must stop the install raises (raise_on_error=True), rather than
returning False.
"""

from __future__ import annotations

from bbsengine6.shop.items import ensure_items

from empyre import building

def ensure_town_shop(args, moniker: str, location: str, bankaccount: str, modulepath: str, *,
                     kind: str | None = None, building_location: str | None = None, **kwargs) -> None:
    """Create an Empyre Building with a Shop capability and menu route on the caller's connection.

    Building identity/account is ensured first, then the shared bbsengine6 Shop record, then the Empyre menu binding.
    ``location`` is the menu route; ``building_location`` is the Building's game-world location. A rerun is idempotent.
    Raises on a refused input or a failed write; does not commit.
    """
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("ensure_town_shop needs conn= (the install's session)")
    if not isinstance(moniker, str) or not moniker.strip():
        raise ValueError("a Shop Building needs a moniker")
    building.ensure_shop(
        args,
        conn,
        moniker,
        kind or moniker,
        building_location or location,
        location,
        bankaccount,
        modulepath,
    )
