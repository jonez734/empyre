"""Live empyre menu modules strictly comply with bbsengine6's skeleton contract (bbsengine6/py/src/skel/main.py).

Each module's entry points are checked with bbsengine6's own check_signature against the skeleton's stubs, and
buildargs must delegate to the package's lib. Dead modules (no references, importing removed ttyio packages) are
not listed here.
"""

import importlib

import pytest

from bbsengine6 import module as bbs_module

skel_main = importlib.import_module("skel.main")

ENTRY_POINTS = ("init", "access", "buildargs", "main")

LIVE_MODULES = (
    "maint.listplayers",
    "maint.mercs",
    "maint.resetempyre",
    "maint.scratchnews",
    "shownews",
    "ship.main",
    "ship.unload",
)


@pytest.mark.parametrize("modname", LIVE_MODULES)
@pytest.mark.parametrize("name", ENTRY_POINTS)
def test_module_entry_point_matches_the_skeleton_contract(modname, name):
    mod = importlib.import_module(f"empyre.{modname}")
    bbs_module.check_signature(getattr(mod, name), getattr(skel_main, name), name=name)


@pytest.mark.parametrize("modname", LIVE_MODULES)
def test_module_buildargs_delegates_to_its_package_lib(modname):
    import inspect

    mod = importlib.import_module(f"empyre.{modname}")
    src = inspect.getsource(mod.buildargs)
    assert "lib.buildargs(" in src or "libship.buildargs(" in src or "shiplib.buildargs(" in src, f"{modname}.buildargs must delegate to its package lib"
