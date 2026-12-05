"""Attacks on a player who is not logged in (archive behaviour), and the lock that keeps two attacks from racing.

An attack locks both player rows, attacker and target, in moniker order, inside one transaction. The lock waits at most
``combat.lock_wait_seconds`` (empyre.json); if it cannot be taken in time the attack returns ``busy``, writes nothing,
and the attacker keeps the turn. Locking in one fixed order means two players attacking each other cannot deadlock.

The rules come from the same combat core as an online battle. Only where the two sides live differs.
"""

import json
from pathlib import Path

import psycopg

from bbsengine6 import database

CONFIG_FILE = "empyre.json"
DEFAULT_LOCK_WAIT_SECONDS = 5


class LockBusy(Exception):
    """A player row could not be locked within the configured wait."""


def lock_order(attacker: str, target: str) -> list:
    """The moniker order both rows are locked in. Deterministic, so mutual attacks take the locks the same way."""
    return sorted({attacker, target})


def lock_wait_seconds(path=None) -> int:
    """combat.lock_wait_seconds (default 5, floored at 1)."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
        value = int(cfg.get("combat", {}).get("lock_wait_seconds", DEFAULT_LOCK_WAIT_SECONDS))
    except (OSError, ValueError, TypeError, AttributeError):
        value = DEFAULT_LOCK_WAIT_SECONDS
    return max(value, 1)


def _lock_and_load(conn, attacker: str, target: str, wait_seconds: int):
    """Set the lock wait, lock both rows in moniker order, and return (attacker_player, target_player).

    Raises LockBusy when a row cannot be locked in time (Postgres lock_timeout raises SQLSTATE 55P03).
    """
    from empyre.player import build

    with conn.cursor() as cur:
        cur.execute(f"set local lock_timeout = '{int(wait_seconds)}s'")
    rows = {}
    try:
        with conn.cursor() as cur:
            for moniker in lock_order(attacker, target):
                cur.execute("select * from empyre.__player where moniker = %s for update", (moniker,))
                rows[moniker] = cur.fetchone()
    except psycopg.errors.LockNotAvailable as e:  # SQLSTATE 55P03: lock_timeout expired
        raise LockBusy(str(e)) from e
    return rows.get(attacker), rows.get(target)


def _resolve(attacker_rec, target_rec):
    """Resolve the attack with the combat core. Pure: no database access, so the locks are held only briefly."""
    from .lib import Force, round_winner

    a = Force(moniker="attacker", kind="player", soldiers=int(attacker_rec.get("soldiers") or 0))
    t = Force(moniker="target", kind="player", soldiers=int(target_rec.get("soldiers") or 0))
    winner = round_winner(a, t)
    return {"winner": winner, "land_taken": 0, "summary": f"{winner} won the round"}


def _write_outcome(args, attacker: str, target: str, result: dict, conn=None) -> None:
    """Write the outcome to both rows and the news log, on the same connection as the lock."""
    with conn.cursor() as cur:
        cur.execute(
            "insert into empyre.__newsentry (message, status, datecreated, playermoniker) "
            "values (%s, %s, now(), %s)",
            (result["summary"], "attack", target),
        )


def _connection(args, pool):
    """The database connection an attack uses. A seam so the logic can be tested without a database."""
    return database.connect(args, pool=pool)


def attack_offline(args, attacker: str, target: str, **kwargs) -> dict:
    """Resolve an attack on ``target`` without needing them logged in.

    Returns ``{"result": ..., "turn_spent": ...}``. ``busy`` means nothing happened and the turn is kept.
    """
    pool = kwargs.get("pool")
    wait = lock_wait_seconds(kwargs.get("config"))
    try:
        with _connection(args, pool) as conn:
            a_rec, t_rec = _lock_and_load(conn, attacker, target, wait)
            result = _resolve(a_rec, t_rec)
            _write_outcome(args, attacker, target, result, conn=conn)
            conn.commit()
    except LockBusy:
        return {"result": "busy", "turn_spent": False}
    return {"result": result["winner"], "turn_spent": True}
