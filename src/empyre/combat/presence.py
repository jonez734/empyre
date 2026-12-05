"""Starting a battle with a player who may be online (see handbook/todo/multi-player-combat.md).

- ``is_online``: a member is online when they hold an unexpired session in ``engine.__session`` (bbsengine6).
- ``notify_target``: an online target is sent a message through ``bbsengine6.message.send``. bed pushes it to them
  through the ``engine_message_recipient`` trigger.
- ``await_response``: waits a bounded time for the target to reply. No reply means the battle runs as the archive does.

The wait is bounded. A target who never answers never blocks the attacker past ``timeout`` seconds.
"""

import time

from bbsengine6 import database

DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_INTERVAL_SECONDS = 1


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def is_online(args, moniker: str, **kwargs) -> bool:
    """True when ``moniker`` has an unexpired session."""
    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "select 1 from engine.__session where moniker = %s and expiry > now() limit 1",
                (moniker,),
            )
            return cur.fetchone() is not None


def _send(args, to: str, body: str, **kwargs) -> int:
    from bbsengine6 import message

    return message.send(
        "empyre:battle",
        [to],
        body,
        sender_moniker=kwargs.get("sender"),
        args=args,
        source="member",
    )


def _send_id_for(args, attacker: str, target: str, **kwargs):
    """Send the battle notice to an online target and return its message id, or None when nothing was sent."""
    if not is_online(args, target, **kwargs):
        return None
    body = f"{attacker} is attacking you. Reply to hold the battle; otherwise it is fought without you."
    message_id = _send(args, target, body, sender=attacker, **kwargs)
    return message_id or None


def notify_target(args, attacker: str, target: str, **kwargs) -> bool:
    """Tell an online target they are being attacked. Returns False (and sends nothing) when they are offline."""
    if not is_online(args, target, **kwargs):
        return False
    body = f"{attacker} is attacking you. Reply to hold the battle; otherwise it is fought without you."
    _send(args, target, body, sender=attacker, **kwargs)
    return True


def response_received(args, message_id: int, **kwargs) -> bool:
    """True once the target has read the battle message, which counts as a response."""
    from bbsengine6 import database as db

    pool = kwargs.get("pool")
    with db.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "select 1 from engine.__message_recipient where message_id = %s and status in ('read','delivered') limit 1",
                (message_id,),
            )
            return cur.fetchone() is not None


def await_response(args, message_id: int, timeout: float = DEFAULT_TIMEOUT_SECONDS,
                   interval: float = DEFAULT_INTERVAL_SECONDS, **kwargs) -> bool:
    """Wait up to ``timeout`` seconds for a response. True if one arrives; False means fight without the target."""
    waited = 0.0
    while waited < timeout:
        if response_received(args, message_id, **kwargs):
            return True
        step = min(interval, timeout - waited)
        _sleep(step)
        waited += step
    return response_received(args, message_id, **kwargs)
