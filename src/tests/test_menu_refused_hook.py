"""The main menu reports a refused module through menu_next's refused hook, not its own result handling.

Written before the change: run() prints its own message and the read_menu call passes no refused hook.
"""

import importlib
import inspect

main_mod = importlib.import_module("empyre.main")


def test_the_main_menu_passes_the_refused_hook_to_read_menu():
    src = inspect.getsource(main_mod.main)
    assert "refused=" in src and "reason_for=" in src


def test_the_main_menu_run_no_longer_prints_its_own_refusal():
    src = inspect.getsource(main_mod.main)
    run_body = src[src.index("def run(module"):src.index("def quit_game")]
    assert "refusal_message" not in run_body and "error running submodule" not in run_body
