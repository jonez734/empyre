"""Empyre Building lifecycle and identity API.

`empyre.__building` is the canonical Empyre record for kind, game-world
location, owner, and bank account. An Empyre Shop is an optional capability on
that Building, represented by the Empyre menu binding and bbsengine6's generic
Shop record. The Shop's owner/account fields are synchronized compatibility
references; they are not a second account or owner source.

This module is deliberately UI-neutral. Callers provide the connection so a
Building, Shop, and BankService operation can participate in one transaction.
"""

from __future__ import annotations

from datetime import datetime, timezone
import re

from bbsengine6 import bank, database
from bbsengine6.bank.account import Account
from bbsengine6.shop import lib as shop_lib
from bbsengine6.shop import owner as shop_owner


class BuildingError(ValueError):
    """A Building/Shop identity is missing or inconsistent."""


def valid_location(location: object) -> bool:
    """Building locations are mainland, town, or island:<island moniker>."""
    if not isinstance(location, str):
        return False
    if location in ("mainland", "town"):
        return True
    match = re.fullmatch(r"island:([A-Za-z0-9][A-Za-z0-9_-]*)", location)
    return match is not None


def get(conn, moniker: str) -> dict | None:
    """Read one Empyre Building as a dict, or return ``None`` if it is absent."""
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select moniker, kind, location, bankaccount, ownermoniker "
            "from empyre.__building where moniker = :moniker",
            moniker=moniker,
        ))
        row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return {key: row[key] for key in ("moniker", "kind", "location", "bankaccount", "ownermoniker")}
    return dict(zip(("moniker", "kind", "location", "bankaccount", "ownermoniker"), row))


def list_buildings(conn, *, kind: str | None = None, location: str | None = None) -> list[dict]:
    """List Buildings, optionally filtered by kind and/or location, by moniker."""
    clauses = []
    params = {}
    if kind is not None:
        clauses.append("kind = :kind")
        params["kind"] = kind
    if location is not None:
        clauses.append("location = :location")
        params["location"] = location
    query = "select moniker, kind, location, bankaccount, ownermoniker from empyre.__building"
    if clauses:
        query += " where " + " and ".join(clauses)
    query += " order by moniker"
    with conn.cursor() as cur:
        database.execute(cur, database.query(query, **params))
        rows = cur.fetchall()
    fields = ("moniker", "kind", "location", "bankaccount", "ownermoniker")
    return [{key: row[key] for key in fields} if isinstance(row, dict) else dict(zip(fields, row))
            for row in rows]


def bank_account(conn, moniker: str) -> str:
    """Return the canonical bank-account moniker for a Building."""
    row = get(conn, moniker)
    if row is None:
        raise BuildingError(f"building {moniker} is missing")
    if not row["bankaccount"]:
        raise BuildingError(f"building {moniker} has no bank account")
    return row["bankaccount"]


def ensure(args, conn, moniker: str, kind: str, location: str, bankaccount: str,
           ownermoniker: str | None = None) -> dict:
    """Ensure a Building identity/account row, without replacing an existing identity.

    The bank account is created in the install's currency if absent. Existing
    Building kind, location, account, and a non-null owner are immutable here;
    callers that want to change ownership use :func:`set_owner`.
    """
    for label, value in (("moniker", moniker), ("kind", kind), ("location", location), ("bankaccount", bankaccount)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"building {label} must be a non-empty string")
    if not valid_location(location):
        raise ValueError("building location must be 'mainland', 'town', or 'island:<moniker>'")
    Account(args).ensure(bankaccount, currency="coins", conn=conn)
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select moniker, kind, location, bankaccount, ownermoniker "
            "from empyre.__building where moniker = :moniker for update",
            moniker=moniker,
        ))
        row = cur.fetchone()
        if row is None:
            database.insert(
                args,
                "empyre.__building",
                {"moniker": moniker, "kind": kind, "location": location,
                 "bankaccount": bankaccount, "ownermoniker": ownermoniker},
                primarykey="moniker",
                returnid=False,
                on_conflict="nothing",
                conflict="moniker",
                conn=conn,
                commit=False,
                raise_on_error=True,
            )
        else:
            current = row if isinstance(row, dict) else dict(zip(
                ("moniker", "kind", "location", "bankaccount", "ownermoniker"), row
            ))
            for name, requested in (("kind", kind), ("location", location), ("bankaccount", bankaccount)):
                if current[name] != requested:
                    raise BuildingError(
                        f"building {moniker} has {name}={current[name]!r}, not {requested!r}"
                    )
            if ownermoniker is not None and current["ownermoniker"] != ownermoniker:
                raise BuildingError(f"building {moniker} already has a different owner")
    record = get(conn, moniker)
    if record is None:
        raise BuildingError(f"building {moniker} could not be ensured")
    return record


def seed_from_pool(args, moniker: str, kind: str, location: str, pool_account: str,
                   seed_credits: int, coin_rate: int, *, pool=None, conn=None) -> dict:
    """Fund and create one Building from a credits pool, in one BankService transaction.

    A Building row prevents a repeated seed. An existing account or earlier
    ``building_seed`` ledger entry prevents another transfer but is adopted into
    a missing Building row. A caller-provided connection remains caller-owned;
    an internally opened connection is committed or rolled back here.
    """
    if int(seed_credits) < 0 or int(coin_rate) < 0:
        return {"success": False, "message": "building seed values cannot be negative"}
    coins = int(seed_credits) * int(coin_rate)
    owned = conn is None
    service = bank.BankService(args)
    try:
        with database.connect(args, pool=pool, conn=conn) as session:
            with database.cursor(session) as cur:
                database.execute(cur, database.query(
                    "select pg_advisory_xact_lock(hashtext(:key))",
                    key=f"empyre.building.seed:{moniker}",
                ))
                database.execute(cur, database.query(
                    "select exists (select 1 from empyre.__building where moniker = :moniker) as building_exists, "
                    "exists (select 1 from bank.__account where moniker = :moniker) as account_exists, "
                    "exists (select 1 from bank.__transaction t join bank.__account a on a.id = t.accountid "
                    "where a.moniker = :moniker and t.transactiontype = 'building_seed') as seed_record_exists",
                    moniker=moniker,
                ))
                state = cur.fetchone()
                if isinstance(state, dict):
                    building_exists = state["building_exists"]
                    account_exists = state["account_exists"]
                    seed_record_exists = state["seed_record_exists"]
                else:
                    building_exists, account_exists, seed_record_exists = state
                if building_exists:
                    return {"success": True, "message": f"{moniker} already exists"}

                # Legacy installs may have a funded account but no Building row.
                # Adopt it without another pool transfer, then make the missing
                # canonical identity. A seed ledger row is also a no-refund guard.
                if account_exists or seed_record_exists:
                    with database.cursor(session) as cur:
                        database.execute(cur, database.query(
                            "select currency from bank.__account where moniker = :moniker",
                            moniker=moniker,
                        ))
                        account = cur.fetchone()
                    if account is not None:
                        currency = account["currency"] if isinstance(account, dict) else account[0]
                        if currency != "coins":
                            return {"success": False, "message": f"{moniker} account currency is {currency}, not coins"}
                    Account(args).ensure(moniker, currency="coins", conn=session)
                    ensure(args, session, moniker, kind, location, moniker)
                    if owned:
                        session.commit()
                    return {"success": True, "message": f"{moniker} already seeded; Building record restored"}

            Account(args).ensure(pool_account, currency="credits", conn=session)
            debit = service.remove_funds(
                pool_account,
                int(seed_credits),
                transaction_type="building_seed",
                description=f"seed {moniker}",
                conn=session,
            )
            if not debit.get("success"):
                if owned:
                    session.rollback()
                return {"success": False, "message": debit.get("message", "pool debit refused")}

            Account(args).ensure(moniker, currency="coins", conn=session)
            funded = service.add_funds(
                moniker,
                coins,
                transaction_type="building_seed",
                description=f"seeded from {seed_credits} credits",
                conn=session,
            )
            if not funded.get("success"):
                if owned:
                    session.rollback()
                return {"success": False, "message": funded.get("message", "building account funding refused")}

            ensure(args, session, moniker, kind, location, moniker)
            if owned:
                session.commit()
    except Exception as exc:
        return {"success": False, "message": str(exc).splitlines()[0]}
    return {"success": True, "message": f"{moniker} seeded with {coins} coins", "coins": coins}


def _shop_row(conn, moniker: str) -> dict | None:
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select moniker, bankaccount, ownermoniker from shop.__shop where moniker = :moniker",
            moniker=moniker,
        ))
        row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return {key: row[key] for key in ("moniker", "bankaccount", "ownermoniker")}
    return dict(zip(("moniker", "bankaccount", "ownermoniker"), row))


def ensure_shop(args, conn, moniker: str, kind: str, building_location: str,
                route_location: str, bankaccount: str, modulepath: str) -> dict:
    """Ensure an Empyre Building, its shared Shop capability, and its menu binding.

    When backfilling an old Shop, its existing Shop account and owner seed the
    missing Building fields. Once a Building exists, it is authoritative and
    any account/owner mismatch is refused instead of silently reassigned.
    """
    existing_building = get(conn, moniker)
    existing_shop = _shop_row(conn, moniker)
    if existing_building is not None:
        account = existing_building["bankaccount"]
        owner = existing_building["ownermoniker"]
    elif existing_shop is not None:
        account = existing_shop["bankaccount"]
        owner = existing_shop["ownermoniker"]
    else:
        account = bankaccount
        owner = None

    building = ensure(args, conn, moniker, kind, building_location, account, ownermoniker=owner)
    if existing_shop is None:
        shop_lib.ensure_shop(conn, moniker, building["bankaccount"], modulepath)
        if building["ownermoniker"] is not None:
            result = shop_owner.assign(conn, moniker, building["ownermoniker"], sysop=True, args=args)
            if not result["success"]:
                raise BuildingError(result["message"])
    else:
        if existing_shop["bankaccount"] != building["bankaccount"]:
            raise BuildingError(f"Shop {moniker} bank account does not match its Building")
        if existing_shop["ownermoniker"] != building["ownermoniker"]:
            raise BuildingError(f"Shop {moniker} owner does not match its Building")

    with conn.cursor() as cur:
        database.insert(
            args,
            "empyre.__shop",
            {"moniker": moniker, "location": route_location},
            primarykey="moniker",
            returnid=False,
            on_conflict="nothing",
            conflict="moniker",
            conn=conn,
            commit=False,
            raise_on_error=True,
        )
    return building


def shop_consistency_error(conn, moniker: str) -> str | None:
    """Return a diagnostic when a Shop is not linked to its canonical Building."""
    building = get(conn, moniker)
    if building is None:
        return f"Shop {moniker} has no Building"
    shop = _shop_row(conn, moniker)
    if shop is None:
        return f"Building {moniker} has no shared Shop record"
    if shop["bankaccount"] != building["bankaccount"]:
        return f"Shop {moniker} bank account does not match its Building"
    if shop["ownermoniker"] != building["ownermoniker"]:
        return f"Shop {moniker} owner does not match its Building"
    with conn.cursor() as cur:
        database.execute(cur, database.query(
            "select moniker from empyre.__shop where moniker = :moniker",
            moniker=moniker,
        ))
        if cur.fetchone() is None:
            return f"Shop {moniker} has no Empyre menu binding"
    return None


def _set_owner(args, conn, moniker: str, ownermoniker: str | None, sysop: bool) -> dict:
    if sysop is not True:
        return {"success": False, "message": "only a sysop may change a Building owner"}
    if get(conn, moniker) is None:
        return {"success": False, "message": f"building {moniker} is missing"}

    with conn.cursor() as cur:
        if ownermoniker is not None:
            database.execute(cur, database.query(
                "select 1 from $engine.__member where moniker = :moniker",
                args=args,
                moniker=ownermoniker,
            ))
            if cur.fetchone() is None:
                return {"success": False, "message": f"no member named {ownermoniker}"}
        is_shop = _shop_row(conn, moniker) is not None

    if is_shop:
        result = (shop_owner.assign(conn, moniker, ownermoniker, sysop=True, args=args) if ownermoniker is not None
                  else shop_owner.clear(conn, moniker, sysop=True, args=args))
        if not result["success"]:
            return result
    changed = database.update(
        args,
        "empyre.__building",
        moniker,
        {"ownermoniker": ownermoniker, "dateupdated": datetime.now(timezone.utc)},
        primarykey="moniker",
        conn=conn,
        commit=False,
        raise_on_error=True,
    )
    if changed is not True:
        return {"success": False, "message": f"building {moniker} is missing"}
    label = "unowned" if ownermoniker is None else f"owned by {ownermoniker}"
    return {"success": True, "message": f"building {moniker} is {label}"}


def set_owner(args, conn, moniker: str, ownermoniker: str, sysop: bool) -> dict:
    """Set a Building owner and synchronize the Shop reference in the same transaction."""
    return _set_owner(args, conn, moniker, ownermoniker, sysop)


def clear_owner(args, conn, moniker: str, sysop: bool) -> dict:
    """Clear a Building owner and synchronize the Shop reference in the same transaction."""
    return _set_owner(args, conn, moniker, None, sysop)


def sync_shop_owner(args, conn, moniker: str, ownermoniker: str | None) -> dict:
    """Callback for bbsengine6.shop.office after it updates the shared Shop owner."""
    changed = database.update(
        args,
        "empyre.__building",
        moniker,
        {"ownermoniker": ownermoniker, "dateupdated": datetime.now(timezone.utc)},
        primarykey="moniker",
        conn=conn,
        commit=False,
        raise_on_error=True,
    )
    if changed is not True:
        return {"success": False, "message": f"building {moniker} is missing"}
    return {"success": True, "message": f"building {moniker} owner synchronized"}
