"""The empyre:global feed has one shared budget per minute. Each news item counts once, however many subscribers receive it.

- messages.global_rate_limit_per_minute in empyre.json; unset or null means no cap (the default).
- publish_news reserves one slot before fan-out. A refused item writes no feed rows; its news table entry is written
  separately and is never rate-limited.
"""

import json

from empyre import global_channel as gc


def test_the_per_minute_limit_defaults_to_no_cap(tmp_path):
    assert gc.feed_rate_limit_per_minute(tmp_path / "missing.json") is None


def test_the_per_minute_limit_reads_the_configured_value(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"messages": {"global_rate_limit_per_minute": 5}}))
    assert gc.feed_rate_limit_per_minute(p) == 5


def test_a_non_numeric_limit_is_no_cap(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"messages": {"global_rate_limit_per_minute": "lots"}}))
    assert gc.feed_rate_limit_per_minute(p) is None


def test_a_refused_item_writes_no_feed_rows(monkeypatch):
    sent = []
    monkeypatch.setattr(gc, "subscribers", lambda **k: ["ada", "bob"])
    monkeypatch.setattr(gc, "_send_global", lambda text, to, **k: sent.append(to))
    monkeypatch.setattr(gc, "reserve_feed_slot", lambda **k: False)
    assert gc.publish_news("joust won", args=None, pool=None) == 0
    assert sent == []


def test_an_allowed_item_fans_out_to_every_subscriber_for_one_slot(monkeypatch):
    sent = []
    reservations = []
    monkeypatch.setattr(gc, "subscribers", lambda **k: ["ada", "bob", "cy"])
    monkeypatch.setattr(gc, "_send_global", lambda text, to, **k: sent.append(to))
    monkeypatch.setattr(gc, "reserve_feed_slot", lambda **k: reservations.append(1) or True)
    assert gc.publish_news("joust won", args=None, pool=None) == 3
    assert sent == ["ada", "bob", "cy"]
    assert reservations == [1]


def test_with_no_cap_the_slot_is_always_granted(monkeypatch):
    monkeypatch.setattr(gc, "feed_rate_limit_per_minute", lambda path=None: None)
    assert gc.reserve_feed_slot(args=None, pool=None) is True


def test_a_news_entry_is_written_even_when_the_feed_refuses(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import patch

    from empyre import lib as libempyre

    inserted = []
    monkeypatch.setattr(libempyre.database, "insert", lambda *a, **k: inserted.append(a[1]) or 1)
    monkeypatch.setattr(gc, "publish_news", lambda text, **k: 0)
    player = SimpleNamespace(moniker="ada", membermoniker="m1", pool=None)
    libempyre.newsentry(SimpleNamespace(debug=False), "ada was promoted", player=player)
    assert inserted == ["empyre.__newsentry"]
