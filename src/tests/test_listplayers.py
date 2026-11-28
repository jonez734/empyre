"""Maintenance's List Players is open to every signed-in player, not only sysops.

Written before the change: access() currently requires the SYSOP flag, so a regular member is refused.
"""

import argparse
import importlib
from unittest.mock import patch

listplayers = importlib.import_module("empyre.maint.listplayers")


def _args():
    return argparse.Namespace(debug=False, databasename="zoid6test")


def test_a_regular_player_may_list_players():
    with patch("empyre.maint.listplayers.member.checkflag", return_value=False):
        assert listplayers.access(_args(), "run", player=None, pool=None) is True


def test_a_sysop_may_list_players():
    with patch("empyre.maint.listplayers.member.checkflag", return_value=True):
        assert listplayers.access(_args(), "run", player=None, pool=None) is True


from unittest.mock import MagicMock  # noqa: E402


def _rows(n):
    return [{"membermoniker": f"m{i}", "moniker": f"p{i:02d}"} for i in range(n)]


def _run_main(rows, lines, current="p00", keys=("", "q")):
    """Drive listplayers.main with a fake cursor, a fixed terminal height and scripted keypresses.

    Returns the list of io.echo texts (the screen) and the color variables set for each row.
    """
    echoes, colours, inputs = [], [], list(keys)
    cur = MagicMock()
    cur.rowcount = len(rows)
    cur.__enter__ = lambda s: cur
    cur.__exit__ = lambda *a: False
    player = MagicMock(moniker=current, membermoniker="m0")

    def fake_echo(text="", *a, **k):
        echoes.append(str(text))

    def fake_setvar(name, value=None, *a, **k):
        if name == "cic":
            colours.append(value)

    with patch.object(listplayers.io, "echo", side_effect=fake_echo), \
            patch.object(listplayers.io, "setvar", side_effect=fake_setvar), \
            patch.object(listplayers.io, "inputstring", side_effect=lambda *a, **k: inputs.pop(0) if inputs else "q"), \
            patch.object(listplayers.io.terminal, "lines", return_value=lines), \
            patch.object(listplayers.io.terminal, "width", return_value=80), \
            patch.object(listplayers.database, "cursor", return_value=cur), \
            patch.object(listplayers.database, "resultiter", side_effect=lambda c, *a: iter(rows)), \
            patch.object(listplayers.database, "connect") as connect, \
            patch.object(listplayers.libplayer, "load", side_effect=lambda a, m, **k: MagicMock(moniker=m, membermoniker="x", land=1)), \
            patch.object(listplayers.util, "heading"), \
            patch.object(listplayers.member, "checkflag", return_value=False):
        connect.return_value.__enter__ = lambda s: MagicMock()
        connect.return_value.__exit__ = lambda *a: False
        listplayers.main(_args(), player=player, pool=MagicMock())
    return echoes, colours


def test_the_current_player_row_uses_the_highlighted_colour():
    _, colours = _run_main(_rows(3), lines=40, current="p01")
    assert "{listbox.item.highlighted}" in colours
    assert colours.index("{listbox.item.highlighted}") < len(colours)


def test_other_rows_use_the_normal_colour():
    _, colours = _run_main(_rows(3), lines=40, current="p01")
    assert "{listbox.item.normal}" in colours


def test_the_page_size_follows_the_terminal_height():
    echoes, _ = _run_main(_rows(60), lines=12, keys=("q",))
    rows_shown = [e for e in echoes if "p" in e and "land" not in e and "moniker" not in e]
    assert 0 < len(rows_shown) < 60


def test_the_next_page_appears_after_enter():
    first, _ = _run_main(_rows(60), lines=12, keys=("q",))
    both, _ = _run_main(_rows(60), lines=12, keys=("", "q"))
    assert len(both) > len(first)
