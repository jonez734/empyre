"""The empyre:global channel: every news entry, sent to each subscribed empyre player.

Subscription is stored (bbsengine6 engine.__channel_subscriber) and opt-in. Only empyre players may subscribe: empyre
registers a players-only subscribe authority for this channel. A new player is subscribed and sent a welcome that
explains mute and unsubscribe. A deleted player's subscription is removed. Each news entry becomes one message per
subscriber, so mute and pending work per member. Mute is push-only (see bbsengine6 and bed).

The rate limit is messages.global_rate_limit_per_hour in empyre.json. None (the default) means no cap.
"""

import json
import re
from pathlib import Path
from typing import Any, Optional

CHANNEL = "empyre:global"
PREFIX = "empyre"
CONFIG_FILE = "empyre.json"
# The shared budget is one type row and one fixed sender, so every feed item counts against the same minute window.
FEED_TYPE = CHANNEL
FEED_SENDER = "empyre-feed"
WELCOME_TEMPLATE = "global_welcome"
ANNOUNCE_TEMPLATE = "global_announce"


def feed_rate_limit_per_minute(path=None) -> Optional[int]:
    """messages.global_rate_limit_per_minute: the shared budget of feed items per minute. None (or missing, or
    non-numeric) means no cap."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
        value = cfg.get("messages", {}).get("global_rate_limit_per_minute")
    except (OSError, ValueError, AttributeError):
        return None
    if value is None:
        return None
    try:
        return max(int(value), 0)
    except (TypeError, ValueError):
        return None


def global_rate_limit(path=None) -> Optional[int]:
    """Deprecated alias for the per-minute feed budget, kept so existing callers still resolve."""
    return feed_rate_limit_per_minute(path)


def is_player(moniker: str, **kwargs) -> bool:
    """True when ``moniker`` is an empyre player (a row in empyre.__player)."""
    from bbsengine6 import database

    with database.connect(kwargs["args"], pool=kwargs.get("pool")) as c, c.cursor() as cur:
        cur.execute("select 1 from empyre.__player where moniker = %s", (moniker,))
        return cur.fetchone() is not None


def players_only_authority(channel_name: str, moniker: str, **kwargs) -> Optional[bool]:
    """The subscribe authority for empyre:global. None (no opinion) for other channels; True only for empyre players."""
    if channel_name != CHANNEL:
        return None
    return bool(is_player(moniker, **kwargs))


def _subscribe(moniker: str, **kwargs) -> dict:
    from bbsengine6.services import channel as bb_channel

    return bb_channel.subscriptions.subscribe(moniker, CHANNEL, acting=moniker, **kwargs)


def _unsubscribe(moniker: str, **kwargs) -> dict:
    from bbsengine6.services import channel as bb_channel

    return bb_channel.subscriptions.unsubscribe(moniker, CHANNEL, acting=moniker, **kwargs)


def subscribers(**kwargs) -> list:
    """Every moniker subscribed to empyre:global, oldest first."""
    from bbsengine6.services import channel as bb_channel

    return bb_channel.subscriptions.subscribers(CHANNEL, **kwargs)


def _send_global(text: str, to: str, **kwargs) -> Any:
    """One message on empyre:global to a single recipient. The text is a rendered template (see the callers)."""
    from bbsengine6 import message

    return message.send(CHANNEL, [to], text, sender_moniker=None, args=kwargs.get("args"), source="system")


def load_global_template(name: str) -> str:
    """The text of a global-channel template (skin/tmpl/<name>.tmpl), through bbsengine6's package-data loader."""
    from bbsengine6.util import load_template

    return load_template("empyre", "skin", "tmpl", f"{name}.tmpl").strip()


def _welcome_text(**kwargs) -> str:
    return load_global_template(WELCOME_TEMPLATE)


def on_player_created(moniker: str, **kwargs) -> None:
    """Subscribe a new player to empyre:global and send the welcome that explains mute and unsubscribe."""
    _subscribe(moniker, **kwargs)
    _send_global(_welcome_text(**kwargs), moniker, **kwargs)


def on_player_deleted(moniker: str, **kwargs) -> None:
    """Remove a deleted player's empyre:global subscription."""
    _unsubscribe(moniker, **kwargs)


def reserve_feed_slot(**kwargs) -> bool:
    """Take one slot from the shared feed budget for the minute. True when the item may go out.

    With no cap configured it always grants. With a cap it reserves one slot on the channel's shared type row, so
    the budget is counted once per item, however many subscribers receive it.
    """
    limit = feed_rate_limit_per_minute(kwargs.get("config"))
    if limit is None:
        return True
    from bbsengine6.message.dal import ratelimit

    reserved, _remaining = ratelimit.try_reserve(kwargs["args"], FEED_SENDER, FEED_TYPE)
    return bool(reserved)


def publish_news(text: str, **kwargs) -> int:
    """Send one news entry to every subscriber, one message each. Returns how many were sent.

    The shared feed budget is checked once, before fan-out. A refused item writes no feed rows; the news table entry
    is written separately by newsentry and is never rate-limited.
    """
    if not reserve_feed_slot(**kwargs):
        import logging

        logging.getLogger("empyre.global_channel").warning("empyre:global feed budget reached; item not sent to the feed")
        return 0
    sent = 0
    for moniker in subscribers(**kwargs):
        _send_global(text, moniker, **kwargs)
        sent += 1
    return sent


def register(args, **kwargs) -> None:
    """Startup registration: the empyre channel prefix, the players-only subscribe authority, and the restricted
    empyre:global channel itself. Idempotent: creating an existing channel is left as it is."""
    from bbsengine6.services import channel as bb_channel
    from bbsengine6.services.channel import register_subscribe_authority

    register_subscribe_authority(lambda name, moniker: players_only_authority(name, moniker, args=args, **kwargs))
    service = bb_channel.ChannelService(args)
    if service.get_channel(CHANNEL) is None:
        # A system feed has no owning member: createdby is nullable and references engine.__member.
        service.create_channel(
            CHANNEL,
            createdby=None,
            description="empyre news feed: promotions, new players, battle results",
            subscribe_restricted=True,
        )


def migrate_existing_players(**kwargs) -> int:
    """One-off: subscribe every existing empyre player and send each the announce, then write one news entry that
    says the feed is open. Idempotent for subscriptions (subscribing twice is a no-op), but the announce is sent once per
    player per run, so run it once. Returns the number of players subscribed."""
    from bbsengine6 import database

    with database.connect(kwargs["args"], pool=kwargs.get("pool")) as c, c.cursor() as cur:
        cur.execute("select moniker from empyre.__player order by moniker")
        monikers = [r[0] for r in cur.fetchall()]
    text = load_global_template(ANNOUNCE_TEMPLATE)
    count = 0
    for moniker in monikers:
        _subscribe(moniker, **kwargs)
        _send_global(text, moniker, **kwargs)
        count += 1
    # One news entry for the whole feed, written on the first player's behalf so it lands in the news table.
    if monikers and kwargs.get("news_writer") is not None:
        kwargs["news_writer"](text, monikers[0])
    return count


_PLACEHOLDER = re.compile(r"\{var:([^}]+)\}")
_COLOUR = re.compile(r"\{/?[A-Za-z][A-Za-z0-9_ ]*\}")


def render_news(text: str, values: dict) -> str:
    """Plain text for a news entry: each {var:name} takes its value (a placeholder with no value is kept), and colour
    codes such as {lightblue} are removed. The feed and the news table store this plain text."""
    def fill(m):
        return str(values[m.group(1)]) if m.group(1) in values else m.group(0)

    return _COLOUR.sub("", _PLACEHOLDER.sub(fill, text))


def news_text(name: str, values: dict) -> str:
    """The stored text of a news kind, from its template."""
    return render_news(load_global_template(name), values)

