"""Attacks per day: a throttle on how many attacks a player makes in one calendar day (handbook/todo/attacks-per-day.md).

Pure rules. The count is kept per calendar day: a new day restarts it at zero. The limit comes from
combat.attacks_per_day in empyre.json (default 10; a negative value is treated as 0).
"""

import json
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

CONFIG_FILE = "empyre.json"
DEFAULT_ATTACKS_PER_DAY = 10


def attacks_per_day_limit(path=None) -> int:
    """combat.attacks_per_day, default 10, floored at 0."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
        value = int(cfg.get("combat", {}).get("attacks_per_day", DEFAULT_ATTACKS_PER_DAY))
    except (OSError, ValueError, TypeError, AttributeError):
        value = DEFAULT_ATTACKS_PER_DAY
    return max(value, 0)


def attacks_today(stored_day, stored_count, today) -> int:
    """The attacks already made on ``today``. A stored count from an earlier day does not carry over."""
    if stored_day is None or stored_day != today:
        return 0
    return int(stored_count or 0)


def may_attack(count: int, limit: int) -> bool:
    """An attack is allowed while today's count is under the limit."""
    return count < limit


def record_attack(stored_day, stored_count, today):
    """The (day, count) to store after an attack today: a new day starts at one."""
    return today, attacks_today(stored_day, stored_count, today) + 1


def play_day(timestamp: datetime | None):
    """The calendar day of a play timestamp, or None when there is no timestamp."""
    if timestamp is None:
        return None
    return timestamp.date()


def local_day(instant: datetime, tz_name) -> date:
    """The calendar day of ``instant`` in the player's timezone (engine.__member.tz).

    No timezone, or one that is not a known zone, falls back to UTC: the same fallback as the datelastplayedlocal view.
    """
    zone = timezone.utc
    if tz_name:
        try:
            zone = ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, ValueError):
            zone = timezone.utc
    return instant.astimezone(zone).date()
