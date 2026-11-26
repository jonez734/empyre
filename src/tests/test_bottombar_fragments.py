"""Empyre's bottombar uses bbsengine6's object fragments (init / render / shutdown), not module globals.

Each fragment owns the player and args it renders from. Registration goes through
bbsengine6.bottombar.register_bottombar_fragment with the objects, and unregistration
calls each object's shutdown through the registry.
"""

from unittest.mock import MagicMock, patch

from empyre import lib as empyre_lib


def _player(turns=10, coins=100, moniker="alice", dirty=False):
    p = MagicMock()
    p.turncount = turns
    p.coins = coins
    p.moniker = moniker
    p.isdirty.return_value = dirty
    p.getresource.return_value = {"emoji": "", "singular": "coin", "plural": "coins"}
    return p


def _args(debug=False):
    a = MagicMock()
    a.debug = debug
    return a


def test_the_fragments_are_objects_with_render():
    fragments = empyre_lib.EmpyreBottombarFragments()
    for item in fragments.items():
        assert not callable(item)
        assert callable(getattr(item, "render", None))


def test_register_hands_the_objects_to_bbsengine6_not_bare_functions():
    fragments = empyre_lib.EmpyreBottombarFragments()
    with patch("bbsengine6.bottombar.register_bottombar_fragment") as reg, \
            patch("bbsengine6.bottombar.unregister_bottombar_fragment"):
        fragments.register()
        registered = [c.args[0] for c in reg.call_args_list]
        assert len(registered) == 3
        assert all(not callable(item) for item in registered)
        assert [type(item) for item in registered] == [type(item) for item in fragments.items()]
        fragments.unregister()


def test_turns_fragment_renders_from_its_own_player():
    f = empyre_lib.EmpyreTurnsFragment()
    f.player = _player(turns=10)
    assert f.render() == "%d turns remain" % (empyre_lib.libplayer.TURNSPERDAY - 10)


def test_turns_fragment_caps_turncount_at_the_daily_limit():
    f = empyre_lib.EmpyreTurnsFragment()
    p = _player(turns=10**6)
    f.player = p
    # pluralize() reads a zero count as "no turns remain"; that is the documented behaviour, unchanged.
    assert f.render() == "no turns remain"
    assert p.turncount == empyre_lib.libplayer.TURNSPERDAY


def test_player_fragment_marks_dirty_players():
    f = empyre_lib.EmpyrePlayerFragment()
    f.player = _player(moniker="bob", dirty=True)
    assert f.render() == "*bob"


def test_coins_fragment_shows_debug_only_when_debugging():
    f = empyre_lib.EmpyreCoinsFragment()
    f.player = _player(coins=100)
    f.args = _args(debug=True)
    assert f.render().endswith("| debug")
    f.args = _args(debug=False)
    assert "debug" not in f.render()


def test_fragments_render_nothing_without_a_player():
    for cls in (empyre_lib.EmpyreTurnsFragment, empyre_lib.EmpyrePlayerFragment, empyre_lib.EmpyreCoinsFragment):
        f = cls()
        f.player = None
        assert f.render() == ""


def test_setbottombar_hands_context_to_the_fragments():
    fragments = empyre_lib.EmpyreBottombarFragments()
    p = _player()
    a = _args()
    fragments.set_context(args=a, player=p)
    for item in fragments.items():
        assert item.player is p
    assert fragments.coins.args is a
