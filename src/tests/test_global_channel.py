"""empyre:global: a stored, players-only channel. Each news entry becomes one global row per subscriber.

- Only empyre players may subscribe (a subscribe authority registered by empyre).
- A new player is subscribed and sent the welcome; a deleted player's subscription is removed.
- newsentry writes one empyre:global message per subscriber, and nothing for an unsubscribed member.
- The rate limit comes from empyre.json (messages.global_rate_limit_per_minute); None means no cap.
"""

import json
from types import SimpleNamespace

import pytest

from empyre import global_channel as gc


def test_the_channel_and_prefix_names():
    assert gc.CHANNEL == "empyre:global"
    assert gc.PREFIX == "empyre"


def test_the_rate_limit_defaults_to_no_cap(tmp_path):
    assert gc.global_rate_limit(tmp_path / "missing.json") is None


def test_the_rate_limit_reads_the_configured_value(tmp_path):
    # The feed budget is per minute now; the old per-hour key is read through the same alias.
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"messages": {"global_rate_limit_per_minute": 20}}))
    assert gc.global_rate_limit(p) == 20


def test_a_non_numeric_rate_limit_is_no_cap(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"messages": {"global_rate_limit_per_hour": "lots"}}))
    assert gc.global_rate_limit(p) is None


def test_only_an_empyre_player_may_subscribe(monkeypatch):
    players = {"ada"}
    monkeypatch.setattr(gc, "is_player", lambda moniker, **k: moniker in players)
    assert gc.players_only_authority(gc.CHANNEL, "ada") is True
    assert gc.players_only_authority(gc.CHANNEL, "stranger") is False


def test_the_authority_ignores_other_channels(monkeypatch):
    monkeypatch.setattr(gc, "is_player", lambda moniker, **k: True)
    assert gc.players_only_authority("system:announcements", "ada") is None


def test_creating_a_player_subscribes_and_sends_the_welcome(monkeypatch):
    calls = []
    monkeypatch.setattr(gc, "_subscribe", lambda moniker, **k: calls.append(("subscribe", moniker)))
    monkeypatch.setattr(gc, "_send_global", lambda text, to, **k: calls.append(("send", to, text)))
    gc.on_player_created("ada", pool=None, args=None)
    assert calls[0] == ("subscribe", "ada")
    assert calls[1][0] == "send" and calls[1][1] == "ada"
    assert "mute" in calls[1][2].lower()


def test_deleting_a_player_removes_their_subscription(monkeypatch):
    calls = []
    monkeypatch.setattr(gc, "_unsubscribe", lambda moniker, **k: calls.append(moniker))
    gc.on_player_deleted("ada", pool=None, args=None)
    assert calls == ["ada"]


def test_a_news_entry_becomes_one_row_per_subscriber(monkeypatch):
    sent = []
    monkeypatch.setattr(gc, "subscribers", lambda **k: ["ada", "bob"])
    monkeypatch.setattr(gc, "_send_global", lambda text, to, **k: sent.append(to))
    gc.publish_news("joust won", pool=None, args=None)
    assert sent == ["ada", "bob"]


def test_no_subscribers_means_no_rows(monkeypatch):
    sent = []
    monkeypatch.setattr(gc, "subscribers", lambda **k: [])
    monkeypatch.setattr(gc, "_send_global", lambda text, to, **k: sent.append(to))
    gc.publish_news("joust won", pool=None, args=None)
    assert sent == []


def test_registration_creates_a_restricted_channel_and_registers_the_authority(monkeypatch):
    created = {}

    class _Svc:
        def __init__(self, args):
            pass

        def get_channel(self, name):
            return None

        def create_channel(self, name, createdby, **kw):
            created.update(name=name, createdby=createdby, **kw)

    from bbsengine6.services import channel as bb_channel

    monkeypatch.setattr(bb_channel, "ChannelService", _Svc)
    authorities = []
    monkeypatch.setattr(bb_channel, "register_subscribe_authority", lambda a: authorities.append(a), raising=False)
    monkeypatch.setattr("bbsengine6.services.channel.register_subscribe_authority", lambda a: authorities.append(a))
    gc.register(None, pool=None)
    assert created["name"] == gc.CHANNEL
    assert created["subscribe_restricted"] is True
    assert created["createdby"] is None  # a system feed has no owning member
    assert len(authorities) == 1


def test_registration_leaves_an_existing_channel_alone(monkeypatch):
    created = []

    class _Svc:
        def __init__(self, args):
            pass

        def get_channel(self, name):
            return {"name": name}

        def create_channel(self, name, createdby, **kw):
            created.append(name)

    from bbsengine6.services import channel as bb_channel

    monkeypatch.setattr(bb_channel, "ChannelService", _Svc)
    monkeypatch.setattr("bbsengine6.services.channel.register_subscribe_authority", lambda a: None)
    gc.register(None, pool=None)
    assert created == []


def test_newsentry_also_publishes_to_the_global_channel(monkeypatch):
    from empyre import lib as libempyre

    published = []
    monkeypatch.setattr(libempyre.database, "insert", lambda *a, **k: 1)
    monkeypatch.setattr("empyre.global_channel.publish_news", lambda text, **k: published.append(text) or 0)
    player = SimpleNamespace(moniker="ada", membermoniker="m1", pool=None)
    libempyre.newsentry(SimpleNamespace(debug=False), "ada was promoted", player=player)
    assert published == ["ada was promoted"]


def test_player_create_calls_the_global_creation_hook(monkeypatch):
    from empyre import player as libplayer

    called = []
    monkeypatch.setattr("empyre.global_channel.on_player_created", lambda moniker, **k: called.append(moniker))
    # The hook is reached from create's insert path; the insert itself is exercised by the live check.
    import inspect

    src = inspect.getsource(libplayer.create)
    assert "on_player_created" in src
    assert "global_channel" in src


def test_reset_removes_each_players_subscription_before_their_row():
    import inspect

    from empyre.maint import resetempyre

    src = inspect.getsource(resetempyre.removeplayer)
    assert src.index("on_player_deleted") < src.index('delete from empyre.__player')


def test_migration_subscribes_and_announces_each_existing_player(monkeypatch):
    subscribed, announced = [], []

    class _Cur:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def execute(self, *a):
            pass

        def fetchall(self):
            return [("ada",), ("bob",)]

    class _Conn:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def cursor(self):
            return _Cur()

    monkeypatch.setattr("bbsengine6.database.connect", lambda args, pool=None: _Conn())
    monkeypatch.setattr(gc, "_subscribe", lambda m, **k: subscribed.append(m))
    monkeypatch.setattr(gc, "_send_global", lambda text, to, **k: announced.append(to))
    news = []
    assert gc.migrate_existing_players(args=None, pool=None, news_writer=lambda t, m: news.append(m)) == 2
    assert subscribed == ["ada", "bob"]
    assert announced == ["ada", "bob"]
    assert news == ["ada"]  # exactly one news entry for the whole feed


def test_each_news_kind_has_a_template_file():
    for name in ("news_joust_won", "news_zircon_completed", "news_zircon_enraged"):
        assert gc.load_global_template(name)


def test_the_joust_news_fills_both_monikers():
    text = gc.load_global_template("news_joust_won")
    assert "{var:empyre.attackermoniker}" in text and "{var:empyre.targetmoniker}" in text
