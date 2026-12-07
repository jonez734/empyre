"""`empyre history` is a subcommand, not part of the default play run, so it never changes how a play ends."""

from empyre import lib as empyre_lib


def test_history_is_a_subcommand():
    assert "history" in empyre_lib.SUBCOMMANDS


def test_history_is_not_a_default_module():
    assert "history" not in empyre_lib.DEFAULT_MODULES


def test_default_modules_still_end_with_the_end_of_turn_report():
    assert empyre_lib.DEFAULT_MODULES[-1] == "endofturnreport"


def test_empyre_history_parses_to_the_history_subcommand():
    parser = empyre_lib.buildargs()
    args = parser.parse_args(["history"])
    assert args._subparser == "history"


def test_history_screen_is_importable_and_has_a_main():
    import importlib

    mod = importlib.import_module("empyre.history")
    assert callable(getattr(mod, "main", None))
