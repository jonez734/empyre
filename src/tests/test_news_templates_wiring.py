"""News kinds are written from their templates. Stored news is plain text: placeholders are filled and colour codes removed."""

from empyre import global_channel as gc


def test_render_fills_placeholders_and_drops_colour_codes():
    text = gc.load_global_template("news_joust_won")
    out = gc.render_news(text, {"empyre.attackermoniker": "ada", "empyre.targetmoniker": "bob"})
    assert out == "ada wins joust - bob is shamed"


def test_render_keeps_a_placeholder_it_was_not_given():
    out = gc.render_news("hello {var:empyre.moniker}", {})
    assert out == "hello {var:empyre.moniker}"


def test_the_zircon_news_text_is_its_template():
    assert gc.load_global_template("news_zircon_completed") == "You have completed the Zircon Quest"
    assert gc.load_global_template("news_zircon_enraged") == "You have enraged Zircon"


def test_joust_news_is_built_from_its_template(monkeypatch):
    import argparse
    from types import SimpleNamespace
    from unittest.mock import MagicMock, patch

    from empyre.combat import joust

    sent = []
    player = MagicMock(moniker="ada", membermoniker="m1", land=1000, nobles=5, horses=5, serfs=1000, coins=500,
                       grain=5000, shipyards=1, isdirty=False)
    other = MagicMock(moniker="bob", membermoniker="m2", land=500, nobles=2, isdirty=False)
    with patch("empyre.combat.joust.io.echo"), patch("empyre.combat.joust.libempyre.setbottombar"), \
         patch("empyre.combat.joust.libempyre.newsentry", side_effect=lambda a, text, **k: sent.append(text)), \
         patch("empyre.combat.joust.util.diceroll", return_value=1), \
         patch.object(player, "adjust"), patch.object(player, "save"), patch.object(other, "adjust"), patch.object(other, "save"):
        joust.main(argparse.Namespace(debug=False), player=player, otherplayer=other)
    assert sent == ["ada wins joust - bob is shamed"]
