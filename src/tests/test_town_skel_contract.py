"""empyre.town's entry points strictly comply with bbsengine6's skeleton contract (bbsengine6/py/src/skel/main.py).

Each entry point is checked with bbsengine6's own check_signature against the skeleton's stub, so the contract is
the engine's, not a copy. buildargs delegates to the town lib, as the skeleton does.
"""

import importlib
import inspect

import pytest

from bbsengine6 import module as bbs_module

skel_main = importlib.import_module("skel.main")
town_main = importlib.import_module("empyre.town.main")
town_lib = importlib.import_module("empyre.town.lib")

ENTRY_POINTS = ("init", "access", "buildargs", "main")


@pytest.mark.parametrize("name", ENTRY_POINTS)
def test_town_entry_point_matches_the_skeleton_contract(name):
    stub = getattr(skel_main, name)
    obj = getattr(town_main, name)
    bbs_module.check_signature(obj, stub, name=name)


def test_town_buildargs_delegates_to_the_town_lib():
    src = inspect.getsource(town_main.buildargs)
    assert "lib.buildargs(" in src, "town buildargs must delegate to lib.buildargs, as the skeleton does"


def test_the_town_lib_owns_buildargs_and_the_choice_argument():
    assert callable(getattr(town_lib, "buildargs", None))
    lib_src = inspect.getsource(town_lib.buildargs)
    assert "--choice" in lib_src


TOWN_SUBMODULES = (
    "changetaxrate", "juicebar", "lucifersden", "naturaldisasterbank",
    "realtorsadvice", "soldierpromotion", "trainsoldiers",
)


@pytest.mark.parametrize("submodule", TOWN_SUBMODULES)
@pytest.mark.parametrize("name", ENTRY_POINTS)
def test_every_town_submodule_matches_the_skeleton_contract(submodule, name):
    mod = importlib.import_module(f"empyre.town.{submodule}")
    stub = getattr(skel_main, name)
    obj = getattr(mod, name)
    bbs_module.check_signature(obj, stub, name=name)


@pytest.mark.parametrize("submodule", TOWN_SUBMODULES)
def test_every_town_submodule_buildargs_delegates_to_lib(submodule):
    mod = importlib.import_module(f"empyre.town.{submodule}")
    assert "lib.buildargs(" in inspect.getsource(mod.buildargs), f"{submodule}.buildargs must delegate to lib"
