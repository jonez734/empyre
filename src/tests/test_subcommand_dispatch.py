"""A subcommand runs its own module. 'empyre quests' must not open the main menu.

run_game() picks the module to run: the subcommand's module when one is given, otherwise the main menu.
"""

import argparse
from unittest.mock import patch

from empyre import __main__ as em
from empyre import lib


def _run(argv):
    parser = lib.buildargs()
    args = parser.parse_args(argv)
    args.modules = [args._subparser] if args._subparser else list(lib.DEFAULT_MODULES)
    calls = []
    with patch.object(lib, "runmodule", side_effect=lambda a, m, **k: calls.append(m) or True):
        em.run_game(args)
    return calls


def test_a_plain_run_opens_the_main_menu():
    assert _run([]) == ["main"]


def test_empyre_quests_runs_the_quests_module_not_the_main_menu():
    assert _run(["quests"]) == ["quests"]


def test_other_subcommands_run_their_own_module():
    assert _run(["town"]) == ["town"]


def test_only_the_entry_point_initialises_the_bottombar():
    """__main__ initialises the bottombar once for every run. A menu must not call bottombar.init() itself: quests did,
    without importing bottombar, so 'empyre quests' failed with NameError once it reached the menu."""
    import inspect
    from pathlib import Path

    import ast

    quests_main = Path(__file__).resolve().parents[1] / "empyre" / "quests" / "main.py"
    tree = ast.parse(quests_main.read_text(encoding="utf-8"))
    calls = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Name) and n.func.value.id == "bottombar"
    ]
    assert calls == [], "quests/main.py must not call bottombar (the entry point initialises it)"
    assert "bottombar.init()" in inspect.getsource(em.main)
