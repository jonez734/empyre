"""Unloading at an island: timber goes to the island's stock; everything else (and every mainland unload) to the player."""

from empyre.ship import unload


def test_timber_at_an_island_goes_to_the_island():
    assert unload.destination("island:Spice Isle", "timber") == ("island", "Spice Isle")


def test_timber_at_the_mainland_goes_to_the_player():
    assert unload.destination("mainland", "timber") == ("player", None)


def test_other_goods_at_an_island_still_go_to_the_player():
    assert unload.destination("island:Spice Isle", "grain") == ("player", None)


def test_sea_is_not_a_port_so_unload_goes_to_the_player():
    assert unload.destination("sea:north", "timber") == ("player", None)


class _Cur:
    def __init__(self, row):
        self.row = row
        self.wrote = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=None):
        if sql.lstrip().startswith("select"):
            self.row_fetch = self.row
        else:
            self.wrote = params

    def fetchone(self):
        return self.row_fetch


class _Conn:
    def __init__(self, row):
        self.cur = _Cur(row)

    def cursor(self):
        return self.cur


def test_add_resource_adds_to_existing_island_timber(monkeypatch):
    import json
    from contextlib import contextmanager

    from empyre.island import lib as islandlib

    conn = _Conn(({"timber": {"value": 3}},))

    @contextmanager
    def fake_connect(args, pool=None):
        yield conn

    monkeypatch.setattr(islandlib.database, "connect", fake_connect)
    total = islandlib.add_resource(None, "Spice Isle", "timber", 9, pool=object())
    assert total == 12
    written = json.loads(conn.cur.wrote[0])
    assert written["timber"] == {"value": 12}


def test_add_resource_rejects_non_positive_amounts():
    import pytest

    from empyre.island import lib as islandlib

    with pytest.raises(ValueError):
        islandlib.add_resource(None, "Spice Isle", "timber", 0)
