"""News reaches players through one path: the stored feed (a row per subscriber, pushed by bed). It is not also
published on the live channel, so a connected player never receives the same news twice."""

import inspect
from empyre import global_channel as gc
from empyre.api import handler as api_handler


def test_news_is_not_published_on_the_live_channel():
    # publish_news writes stored rows only; it never calls the transport's publish.
    src = inspect.getsource(gc.publish_news)
    assert "publish(" not in src


def test_the_live_broadcast_does_not_carry_news():
    src = inspect.getsource(api_handler)
    # The empyre:news live path is chat only; news never reaches it.
    assert 'if msg_type == "chat_message":' in src
    after_chat = src.split('if msg_type == "chat_message":')[1].split("def unregister_session")[0]
    # Only the chat publish line is there; no news publish, and no news writer, is reached from this path.
    assert "publish(" in after_chat and "publish_news" not in after_chat and "newsentry" not in after_chat


def test_publish_news_writes_stored_rows_and_nothing_live(monkeypatch):
    sent = []
    monkeypatch.setattr(gc, "subscribers", lambda **k: ["ada"])
    monkeypatch.setattr(gc, "_send_global", lambda text, to, **k: sent.append(to))
    assert gc.publish_news("x", args=None, pool=None) == 1
    assert sent == ["ada"]
