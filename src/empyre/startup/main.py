"""empyre's database objects: the install (superuser, run once) and the read-only verify (run on every start).

install_objects() imports the classes and moves them to zoid6, stopping at the first failure, as casino does.
verify() changes nothing: it names every missing item and returns True only when none is missing.
"""

import argparse

from bbsengine6 import database, io

from .. import building
from ..schema_owner import schema_owner

SCHEMA = "empyre"
OWNER = "zoid6"
EXPECTED_BUILDINGS = (
    ("sawmill_mainland_1", "sawmill", "mainland"),
    ("market", "market", "town"),
    ("ironworks", "ironworks", "town"),
)

# The object list is the install's (empyre.install.objects): one copy, read here so verify and install cannot drift.
from ..install.objects import CLASSES, REQUIRED  # noqa: E402  (the one copy of the object list)


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    from empyre.combat import presence as _battle_presence

    _battle_presence.register_handlers()

    from empyre import global_channel as _global_channel

    _global_channel.register(args, **kwargs)

    io.register_emojis(
        {
            "dragon": "\U0001f409",  # 🐉
            "tree": "\U0001f333",  # 🌳
            "wood": "\U0001fab5",  # 🪵
            "cityscape": "\U0001f3d9",  # 🏙
            "desert": "\U0001f3dc",  # 🏜
            "farmer": "\U0001f9d1",  # 👤
            "hammer": "\U0001f528",  # 🔨
        }
    )
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def _relation_owners(conn) -> dict:
    """Owner of each empyre table, view and sequence. Read-only."""
    with conn.cursor() as cur:
        database.execute(cur, database.query(
                "select c.relname, pg_get_userbyid(c.relowner) from pg_class c "
                "join pg_namespace n on n.oid = c.relnamespace "
                "where n.nspname = :schema and c.relkind in ('r','v','S','p','m')",
                schema=SCHEMA,
            ))
        return {name: owner for name, owner in cur.fetchall()}


def _missing_items(args, conn) -> list:
    """Each item that is not as required. Empty when the install is complete. Changes nothing."""
    missing = []
    if database.schemaexists(args, SCHEMA, conn=conn) is False:
        return [f"schema {SCHEMA} is missing"]
    if schema_owner(conn) != OWNER:
        missing.append(f"schema {SCHEMA} is not owned by {OWNER}")
    classes_missing = False
    for cls in REQUIRED:
        if database.classexists(args, cls, conn=conn) is False:
            missing.append(f"class {cls} is missing")
            classes_missing = True
    # Dependent verification queries require the base classes. Report missing
    # objects instead of letting a later SELECT raise undefined_table.
    if classes_missing:
        return missing
    for name, owner in sorted(_relation_owners(conn).items()):
        if owner != OWNER:
            missing.append(f"{SCHEMA}.{name} is owned by {owner}, not {OWNER}")
    shop_objects_missing = _shop_objects_missing(conn)
    missing.extend(shop_objects_missing)
    for moniker, kind, location in EXPECTED_BUILDINGS:
        missing.extend(_building_missing(conn, moniker, kind, location))
    for shop in ("ironworks", "market"):
        if not _shop_record_exists(conn, shop):
            missing.append(f"shop record {shop} is missing from empyre.__shop (run empyre --install)")
        if "shop.__shop is missing" not in shop_objects_missing:
            missing.extend(_shared_shop_missing(conn, shop))
    missing.extend(_ledger_missing(conn))
    missing.extend(_currency_missing(conn))
    return missing


def _building_missing(conn, moniker: str, kind: str, location: str) -> list:
    """Verify one expected Building's identity and supported location. Read-only."""
    record = building.get(conn, moniker)
    if record is None:
        return [f"Building {moniker} is missing (run empyre --install)"]
    problems = []
    actual_kind = record.get("kind")
    actual_location = record.get("location")
    if actual_kind != kind:
        problems.append(f"Building {moniker} has kind {actual_kind!r}, expected {kind!r}")
    if not building.valid_location(actual_location):
        problems.append(f"Building {moniker} has invalid location {actual_location!r}")
    elif actual_location != location:
        problems.append(f"Building {moniker} has location {actual_location!r}, expected {location!r}")
    account = record.get("bankaccount")
    if not account:
        problems.append(f"Building {moniker} has no bank account")
    else:
        with conn.cursor() as cur:
            database.execute(cur, database.query(
                "select moniker from bank.__account where moniker = :account",
                account=account,
            ))
            if cur.fetchone() is None:
                problems.append(f"Building {moniker} bank account {account} is missing")
    return [f"{problem} (run empyre --install or reconcile the Building record)" for problem in problems]


SHOP_OBJECTS = (
    ("shop", "__shop"), ("shop", "shop"),
    ("shop", "__shop_item"), ("shop", "shop_item"),
    ("shop", "__shop_storage"), ("shop", "shop_storage"),
)


def _shared_shop_missing(conn, moniker: str = "ironworks") -> list:
    """The shared Shop record and its Building base agree on account and owner. Read-only."""
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select moniker, bankaccount from shop.__shop where moniker = :moniker",
            moniker=moniker,
        ))
        row = cur.fetchone()
    if row is None:
        return [f"shop record {moniker} is missing from shop.__shop (run empyre --install)"]
    bank = row["bankaccount"] if isinstance(row, dict) else row[1]
    if bank is None:
        return [f"shop record {moniker} has no bank account (run empyre --install)"]
    error = building.shop_consistency_error(conn, moniker)
    if error is not None:
        return [f"{error} (run empyre --install or reconcile the Building/Shop records)"]
    return []


def _ledger_missing(conn) -> list:
    """The ledger records the shop that produced each row: bank.__transaction.shopmoniker. Read-only."""
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select column_name from information_schema.columns "
            "where table_schema = 'bank' and table_name = '__transaction' and column_name = 'shopmoniker'"
        ))
        if cur.fetchone() is None:
            return ["bank.__transaction.shopmoniker is missing (apply the shop ledger change)"]
    return []


def _currency_missing(conn) -> list:
    """The Empyre pool and every Building account use coins; zoid6's seed pool stays credits. Read-only."""
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select distinct a.moniker, a.currency from bank.__account a "
            "where (a.moniker = 'empyre_bank' or a.moniker in "
            "(select bankaccount from empyre.__building)) and a.currency <> 'coins'"
        ))
        rows = cur.fetchall()
    return [f"account {(r['moniker'] if isinstance(r, dict) else r[0])} is not coins (run empyre --install)"
            for r in rows]


def _shop_objects_missing(conn) -> list:
    """The shop tables and views exist. Read-only."""
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select table_schema, table_name from information_schema.tables "
            "where table_schema in ('shop', 'empyre')"
        ))
        present = {(r["table_schema"], r["table_name"]) if isinstance(r, dict) else (r[0], r[1]) for r in cur.fetchall()}
    return [f"{schema}.{name} is missing" for schema, name in SHOP_OBJECTS if (schema, name) not in present]


def _shop_record_exists(conn, moniker: str) -> bool:
    """True when the shop record exists. Read-only."""
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select moniker from empyre.__shop where moniker = :moniker",
            moniker=moniker,
        ))
        return cur.fetchone() is not None


def main(args, **kwargs) -> bool:
    """Read-only check: prints each missing item and returns True only when none is missing. Changes nothing.

    Uses the connection runmodule passes in (kwargs["conn"]) so the check sees the same session as the caller. It
    opens its own session only when none is given, so it can also run standalone.
    """
    conn = kwargs.get("conn")
    if conn is not None:
        missing = _missing_items(args, conn)
    else:
        with database.context_pool(args, dbname=args.databasename) as _pool, database.connect(args, pool=_pool) as _conn:
            missing = _missing_items(args, _conn)
    for item in missing:
        io.echo(f"missing: {item}", level="error")
    return not missing
