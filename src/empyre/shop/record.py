"""Read a shop's record from the shared shop.__shop table (bbsengine6). Any shop, by moniker."""


def bank_account(conn, moniker: str):
    """The bank account a shop trades through, or None if the shop has no record."""
    with conn.cursor() as cur:
        cur.execute("select bankaccount from shop.__shop where moniker = %s", (moniker,))
        row = cur.fetchone()
    return None if row is None else row["bankaccount"]


def owner(conn, moniker: str):
    """The shop's owner (an engine member moniker), or None."""
    with conn.cursor() as cur:
        cur.execute("select ownermoniker from shop.__shop where moniker = %s", (moniker,))
        row = cur.fetchone()
    return None if row is None else row["ownermoniker"]
