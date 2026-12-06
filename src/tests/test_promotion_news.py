"""A promotion is news: it is written as a news entry, and so reaches empyre:global. A demotion stays on screen."""

from unittest.mock import patch

from empyre import player as libplayer


def _run_adjust_with_rank(old, new, news):
    p = libplayer.Player.__new__(libplayer.Player)
    p.previousrank = old
    p.rank = old
    p.moniker = "ada"
    p.membermoniker = "m1"
    p.args = None
    p.pool = None
    p.daterankchanged = None
    with patch.object(libplayer, "calculaterank", return_value=new), \
         patch.object(libplayer, "getranktitle", side_effect=lambda args, r: type("T", (), {"title": lambda self: f"rank{r}"})()), \
         patch.object(libplayer.io, "echo", lambda *a, **k: None), \
         patch.object(libplayer, "_record_news", lambda *a, **k: news.append(a)):
        p._announce_rank_change(old, new)
    return p


def test_a_promotion_is_recorded_as_news():
    news = []
    _run_adjust_with_rank(0, 1, news)
    assert len(news) == 1
    assert "promoted" in news[0][1]


def test_a_demotion_is_not_news():
    news = []
    _run_adjust_with_rank(2, 1, news)
    assert news == []


def test_newsentry_passes_the_player_pool_to_the_insert(monkeypatch):
    from types import SimpleNamespace

    import empyre.lib as libempyre

    seen = {}
    monkeypatch.setattr(libempyre.database, "insert", lambda args, table, items, **k: seen.update(k) or 1)
    monkeypatch.setattr("empyre.global_channel.publish_news", lambda text, **k: 0)
    player = SimpleNamespace(moniker="ada", membermoniker="m1", pool="POOL")
    libempyre.newsentry(SimpleNamespace(debug=False), "x", player=player)
    assert seen["pool"] == "POOL"
