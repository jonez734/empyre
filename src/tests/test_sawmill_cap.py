"""The per-owner, per-island cap on sawmills (handbook/todo/sawmill.md, step 6).

One sawmill per owner per island, enforced by refusing the build, never by destroying a building. Mainland is uncapped for
now. An unowned building counts toward nobody's cap. The check is a pure rule over the rows it is given, so it runs without
a database; a database test covers the real table.
"""

import pytest

from empyre import buildings


def _b(owner, location, kind="sawmill"):
    return {"kind": kind, "location": location, "ownermoniker": owner}


def test_a_first_sawmill_on_an_island_is_allowed():
    assert buildings.can_build([], "sawmill", "alice", "island:amarin") is None


def test_a_second_sawmill_for_the_same_owner_on_the_same_island_is_refused():
    have = [_b("alice", "island:amarin")]
    msg = buildings.can_build(have, "sawmill", "alice", "island:amarin")
    assert msg is not None
    assert "alice" in msg and "island:amarin" in msg


def test_the_same_owner_may_hold_a_sawmill_on_each_of_two_islands():
    have = [_b("alice", "island:amarin")]
    assert buildings.can_build(have, "sawmill", "alice", "island:beyond") is None


def test_another_owner_is_not_blocked_by_alices_sawmill():
    have = [_b("alice", "island:amarin")]
    assert buildings.can_build(have, "sawmill", "bob", "island:amarin") is None


def test_an_unowned_sawmill_counts_toward_no_ones_cap():
    have = [_b(None, "island:amarin")]
    assert buildings.can_build(have, "sawmill", "alice", "island:amarin") is None


def test_mainland_is_uncapped_for_an_owner():
    have = [_b("alice", "mainland")]
    assert buildings.can_build(have, "sawmill", "alice", "mainland") is None


def test_the_cap_counts_only_the_kind_being_built():
    have = [_b("alice", "island:amarin", kind="mill")]
    assert buildings.can_build(have, "sawmill", "alice", "island:amarin") is None


def test_the_cap_value_comes_from_config(tmp_path):
    import json
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"buildings": {"sawmill": {"cap_per_owner_per_island": 2}}}), encoding="utf-8")
    have = [_b("alice", "island:amarin")]
    assert buildings.can_build(have, "sawmill", "alice", "island:amarin", path=p) is None


def test_the_cap_reads_the_real_building_table(test_args, test_pool):
    """The rule over the live table: a sawmill owned by a test player on an island blocks a second one there."""
    from bbsengine6 import bank, database
    player, island = "zz_cap_p", "island:zz_cap_isle"
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into engine.__member (moniker, email, loginid, tz, datecreated, credits) "
                        "values (%s, %s, %s, 'UTC', now(), 0) on conflict (moniker) do nothing",
                        (player, "zz_cap@empyre.local", player))
            cur.execute("delete from empyre.__building where moniker like 'zz_cap_%%'")
            cur.execute("delete from bank.__account where moniker like 'zz_cap_%%'")
        c.commit()
    bank.BankService(test_args).account.get_or_create("zz_cap_acct", 0)
    try:
        with database.connect(test_args, pool=test_pool) as c:
            with database.cursor(c) as cur:
                cur.execute("insert into empyre.__building (moniker, kind, location, bankaccount, ownermoniker) "
                            "values ('zz_cap_1', 'sawmill', %s, 'zz_cap_acct', %s)", (island, player))
            c.commit()
            rows = buildings.owned_buildings(c)
        assert buildings.can_build(rows, "sawmill", player, island) is not None
        assert buildings.can_build(rows, "sawmill", player, "island:zz_cap_other") is None
    finally:
        with database.connect(test_args, pool=test_pool) as c:
            with database.cursor(c) as cur:
                cur.execute("delete from empyre.__building where moniker like 'zz_cap_%%'")
                cur.execute("delete from bank.__account where moniker like 'zz_cap_%%'")
                cur.execute("delete from engine.__member where moniker = %s", (player,))
            c.commit()
