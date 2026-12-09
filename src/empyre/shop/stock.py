"""Stock for any shop: the count of an item a shop holds, in empyre.__shop_storage. A shop is named by its moniker.

Works with dict or tuple rows. Changing stock goes through the trade core's explicit-delta adapter, not here."""


def _count_of(row):
    if row is None:
        return None
    return row["count"] if isinstance(row, dict) else row[0]


def count(conn, shop: str, item: str):
    """How many of ``item`` the shop holds, or None if it has no stock row for that item."""
    with conn.cursor() as cur:
        cur.execute("select count from empyre.__shop_storage where shopmoniker = %s and itemmoniker = %s",
                    (shop, item))
        return _count_of(cur.fetchone())


def can_cover(stock_count: int, count: int) -> bool:
    """A sale of ``count`` needs the stock to hold at least that many."""
    return int(stock_count) >= int(count)
