"""Every subcommand module passes bbsengine6's module.check().

bbsengine6 requires buildargs(args, **kwargs). Subcommand modules receive their argparse subparser through
kwargs["subparser"], not as a named parameter, so one signature works for every module.
"""

import argparse
import inspect

import pytest

from empyre import lib as empyre_lib
from bbsengine6 import module


@pytest.mark.parametrize("modname", empyre_lib.SUBCOMMANDS)
def test_subcommand_passes_module_check(modname):
    # A fresh interpreter, the way the framework loads a subcommand. In-process, a test that has already imported
    # empyre.<module>.main can shadow the package main() (see the combat test below), so it is not the runtime contract.
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    code = (
        "import argparse, sys;"
        f"sys.path[:0] = {[str(root / 'src'), str(root.parent / 'bed' / 'src'), str(root.parent / 'bbsengine6' / 'py' / 'src')]!r};"
        "from empyre import lib;"
        f"sys.exit(0 if lib.checkmodule(argparse.Namespace(debug=False, verbose=False), {modname!r}) is True else 1)"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert proc.returncode == 0, f"{modname} failed module.check in a fresh process: {proc.stderr[-300:]}"


@pytest.mark.parametrize("modname", empyre_lib.SUBCOMMANDS)
def test_subcommand_buildargs_takes_subparser_through_kwargs(modname):
    import importlib

    mod = importlib.import_module(f"empyre.{modname}")
    params = list(inspect.signature(mod.buildargs).parameters.values())
    assert [p.name for p in params[:1]] == ["args"]
    assert "subparser" not in [p.name for p in params]
    assert any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params)


def test_buildargs_registers_each_subcommand_with_its_subparser():
    parser = empyre_lib.buildargs()
    ns = parser.parse_args(["town"])
    assert ns._subparser == "town"


@pytest.mark.xfail(
    strict=True,
    reason="empyre/combat/main.py shares its name with the package main() wrapper; importing the submodule "
    "overwrites the wrapper. The fix is a repo-wide naming decision (island, maint, quests and combat all use this "
    "pattern). See TODO.md.",
)
def test_combat_package_main_stays_a_function_after_its_submodule_is_imported():
    # empyre/combat/main.py shares its name with the package's main() wrapper. Importing the submodule binds
    # the module object over the wrapper unless the package restores it, and module.check then rejects combat.
    import importlib
    import inspect

    import empyre.combat as combat_pkg

    importlib.import_module("empyre.combat.main")
    assert inspect.isfunction(combat_pkg.main)
