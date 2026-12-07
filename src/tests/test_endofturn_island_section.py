"""The end of turn report shows each island's census and a total, after the mainland census.

Tests drive the report with patched census_store and io, so no database is used.
"""

import importlib
from unittest.mock import MagicMock, patch

endofturn = importlib.import_module("empyre.endofturnreport")


def player(**over):
    base = dict(moniker="zz_p", serfs=500, grain=0, soldiers=0, nobles=0, markets=0, mills=0, foundries=0,
                shipyards=0, palaces=0, taxrate=0, land=0, combatvictorycount=0, coins=0, rank=0,
                datelastplayed="2026-03-01T12:00:00+00:00")
    base.update(over)
    p = MagicMock(**base)
    # The report reads grain units for a message only when the grain is short; give it a real unit mapping.
    p.getresource.return_value = {"singular": "bushel", "plural": "bushels"}
    return p


def run(p, islands):
    echoed = []
    with patch.object(endofturn, "census_store") as store, \
         patch.object(endofturn.io, "echo", side_effect=lambda *a, **k: echoed.append(str(a[0]) if a else "")), \
         patch.object(endofturn.util, "heading"), \
         patch.object(endofturn, "bank") as bank, \
         patch.object(endofturn, "lib"), \
         patch.object(endofturn, "libplayer"):
        store.run_island_census.return_value = islands
        bank.BankService.return_value.get_balance.return_value = 0
        endofturn.main(MagicMock(debug=False), player=p, pool=MagicMock())
    return echoed, store


def test_island_section_is_shown_for_each_island(monkeypatch):
    islands = [
        {"moniker": "island-a", "start": 600, "births": 4, "deaths": 2, "net": 2, "captured": 0, "colony": 0, "end": 602},
        {"moniker": "island-b", "start": 900, "births": 6, "deaths": 3, "net": 3, "captured": 5, "colony": 0, "end": 908},
    ]
    echoed, _ = run(player(), islands)
    text = "\n".join(echoed)
    assert "island-a" in text and "island-b" in text


def test_island_total_row_follows_the_islands():
    islands = [
        {"moniker": "island-a", "start": 600, "births": 4, "deaths": 2, "net": 2, "captured": 0, "colony": 0, "end": 602},
        {"moniker": "island-b", "start": 900, "births": 6, "deaths": 3, "net": 3, "captured": 5, "colony": 0, "end": 908},
    ]
    echoed, _ = run(player(), islands)
    text = "\n".join(echoed)
    assert "Total" in text
    assert text.index("island-b") < text.index("Total")


def test_census_is_recorded_under_the_plays_timestamp():
    p = player(datelastplayed="2026-03-01T12:00:00+00:00")
    _, store = run(p, [])
    args, kwargs = store.run_island_census.call_args
    assert kwargs.get("turnts") == "2026-03-01T12:00:00+00:00"


def test_a_player_with_no_islands_sees_no_island_section():
    echoed, _ = run(player(), [])
    text = "\n".join(echoed)
    assert "Total" not in text


def test_census_runs_for_the_current_player_only():
    _, store = run(player(moniker="zz_me"), [])
    args, kwargs = store.run_island_census.call_args
    assert args[1] == "zz_me"


def test_colony_recorded_this_play_is_passed_to_the_census():
    p = player()
    p.island_colony = {"island-a": 250}
    _, store = run(p, [])
    args, kwargs = store.run_island_census.call_args
    assert kwargs.get("colony") == {"island-a": 250}


def test_no_colony_this_play_passes_an_empty_map():
    p = player()
    p.island_colony = {}
    _, store = run(p, [])
    args, kwargs = store.run_island_census.call_args
    assert kwargs.get("colony") == {}


def test_the_report_applies_the_mainland_net_to_serfs():
    p = player(serfs=1000)
    p.getresource.return_value = {"singular": "bushel", "plural": "bushels"}
    with patch.object(endofturn.census, "mainland_net",
                      return_value={"start": 1000, "births": 10, "deaths": 30, "immigration": 10,
                                    "starved": 0, "net": -10, "end": 990}) as net:
        run_with_player(p)
    net.assert_called_once()
    assert p.serfs == 990


def test_the_report_starves_serfs_when_grain_given_is_short():
    p = player(serfs=1000, grain=0)
    p.getresource.return_value = {"singular": "bushel", "plural": "bushels"}
    with patch.object(endofturn.census, "mainland_net") as net:
        net.return_value = {"start": 1000, "births": 0, "deaths": 0, "immigration": 0,
                            "starved": 0, "net": 0, "end": 1000}
        run_with_player(p)
    args, kwargs = net.call_args
    assert kwargs.get("given") == 0 or args[1] == 0


def run_with_player(p):
    """Run the report with the given player, so tests can read the player's state afterwards."""
    echoed = []
    with patch.object(endofturn, "census_store") as store, \
         patch.object(endofturn.io, "echo", side_effect=lambda *a, **k: echoed.append(str(a[0]) if a else "")), \
         patch.object(endofturn.util, "heading"), \
         patch.object(endofturn, "bank") as bank, \
         patch.object(endofturn, "lib"), \
         patch.object(endofturn, "libplayer"):
        store.run_island_census.return_value = []
        bank.BankService.return_value.get_balance.return_value = 0
        endofturn.main(MagicMock(debug=False), player=p, pool=MagicMock())
    return echoed


def test_the_player_serf_write_shares_the_island_transaction():
    """The mainland serf change is saved on the same connection as the island census, in one commit."""
    p = player(serfs=1000)
    p.getresource.return_value = {"singular": "bushel", "plural": "bushels"}
    captured = {}

    def fake_census(args, moniker, turnts, pool=None, colony=None, before_commit=None):
        captured["before_commit"] = before_commit
        return []

    with patch.object(endofturn, "census_store") as store, \
         patch.object(endofturn.census, "mainland_net",
                      return_value={"start": 1000, "births": 0, "deaths": 0, "immigration": 0,
                                    "starved": 0, "net": -10, "end": 990}), \
         patch.object(endofturn.io, "echo"), patch.object(endofturn.util, "heading"), \
         patch.object(endofturn, "bank") as bank, patch.object(endofturn, "lib"), \
         patch.object(endofturn, "libplayer"):
        store.run_island_census.side_effect = fake_census
        bank.BankService.return_value.get_balance.return_value = 0
        endofturn.main(MagicMock(debug=False), player=p, pool=MagicMock())
    assert captured["before_commit"] is not None
    conn = MagicMock()
    captured["before_commit"](conn)
    p.update.assert_called_once()
    assert p.update.call_args.kwargs.get("commit") is False
