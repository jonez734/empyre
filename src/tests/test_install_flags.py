"""empyre's install inserts the EMPYRE member flag, idempotently, so a fresh database can grant empyre_member."""

import importlib
import inspect

startup_main = __import__("importlib").import_module("empyre.startup.main")


def test_objects_step_inserts_the_empyre_flag_once_and_idempotently():
    src = inspect.getsource(importlib.import_module("empyre.install.objects").main)
    assert src.count("insert into engine.member_flag") == 1
    assert "'EMPYRE'" in src
    assert "on conflict (name) do nothing" in src
