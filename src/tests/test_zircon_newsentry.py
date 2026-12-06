"""Zircon news entries pass the message text as the newsentry message, with the player as the keyword argument."""

from types import SimpleNamespace
from unittest.mock import patch

import empyre.lib as libempyre
from empyre.quests.zircon import main as zircon


def test_newsentry_receives_the_text_and_the_player_separately():
    # newsentry(args, message, player=...): the text is the second positional argument.
    calls = []
    with patch.object(libempyre, "database") as db:
        db.insert.return_value = 1
        with patch("empyre.global_channel.publish_news", lambda text, **k: calls.append(text) or 0):
            player = SimpleNamespace(moniker="ada", membermoniker="m1", pool=None)
            libempyre.newsentry(SimpleNamespace(debug=False), "You have completed the Zircon Quest", player=player)
    assert calls == ["You have completed the Zircon Quest"]


def test_the_zircon_completion_call_passes_the_text_in_the_message_position():
    import inspect

    src = inspect.getsource(zircon)
    assert 'newsentry(args, "You have completed the Zircon Quest", player=player)' in src
    assert 'newsentry(args, "You have enraged Zircon", player=player)' in src
    assert "newsentry(args, player," not in src
