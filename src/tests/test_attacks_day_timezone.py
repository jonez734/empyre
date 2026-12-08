"""The attacks-per-day calendar day is the player's own day, in the member's timezone (engine.__member.tz).

A member with no timezone set reads as UTC, the same fallback the datelastplayedlocal view uses.
"""

import importlib
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

combat = importlib.import_module("empyre.combat.main")
apd = importlib.import_module("empyre.combat.attacks_per_day")


def test_the_day_is_taken_in_the_members_timezone():
    # 23:30 on the 7th in New York is 04:30 UTC on the 8th: the player's day is still the 7th.
    instant = datetime(2026, 12, 8, 4, 30, tzinfo=timezone.utc)
    assert apd.local_day(instant, "America/New_York") == datetime(2026, 12, 7).date()


def test_no_timezone_falls_back_to_utc():
    instant = datetime(2026, 12, 8, 4, 30, tzinfo=timezone.utc)
    assert apd.local_day(instant, None) == datetime(2026, 12, 8).date()


def test_an_unknown_timezone_falls_back_to_utc():
    instant = datetime(2026, 12, 8, 4, 30, tzinfo=timezone.utc)
    assert apd.local_day(instant, "Not/AZone") == datetime(2026, 12, 8).date()


def test_the_gate_uses_the_members_day_not_the_server_day():
    from types import SimpleNamespace

    # The player attacked at 23:30 New York time on the 7th (04:30 UTC on the 8th) and has used the limit that day.
    p = SimpleNamespace(moniker="zz_a", attacksday=datetime(2026, 12, 7).date(), attackstoday=10)
    instant = datetime(2026, 12, 8, 4, 30, tzinfo=timezone.utc)
    assert combat.attack_allowed(p, today=apd.local_day(instant, "America/New_York"), limit=10) is False
    assert combat.attack_allowed(p, today=apd.local_day(instant, None), limit=10) is True


def test_the_player_defaults_to_no_timezone():
    import importlib

    player = importlib.import_module("empyre.player")
    assert player.Player.tz is None


def test_the_member_timezone_is_read_for_a_player_member(test_args, test_pool):
    """A scratch member with a timezone: the player helper reads it; a member with none reads as None."""
    import importlib

    from bbsengine6 import database

    player = importlib.import_module("empyre.player")
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute(
                "insert into engine.__member (moniker, email, tz) values ('zz_tz_probe', 'zz@example.invalid', 'America/New_York') "
                "on conflict (moniker) do update set tz = excluded.tz"
            )
            cur.execute(
                "insert into engine.__member (moniker, email) values ('zz_tz_none', 'zz2@example.invalid') "
                "on conflict (moniker) do update set tz = null"
            )
        conn.commit()
        try:
            with database.connect(test_args, pool=test_pool) as c2:
                assert player._member_tz(c2, "zz_tz_probe") == "America/New_York"
                assert player._member_tz(c2, "zz_tz_none") is None
                assert player._member_tz(c2, None) is None
        finally:
            with database.connect(test_args, pool=test_pool) as c3:
                with database.cursor(c3) as cur:
                    cur.execute("delete from engine.__member where moniker in ('zz_tz_probe', 'zz_tz_none')")
                c3.commit()
