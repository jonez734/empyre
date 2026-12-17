"""The empyre install, one module per step. Each step runs through libempyre.runmodule with the install's connection.

Each step module provides init, access, buildargs and main(args, **kwargs) -> bool. main reads conn from kwargs and uses
only that session. A step returns False on failure and writes nothing partial.

STEPS is the fixed, ordered list of step names. register() registers every step with bbsengine6 and turns on the
registration gate, so runmodule refuses any install step that was not registered. Names come from this list only,
never from input.
"""

from bbsengine6 import module as bbs_module

# The install's steps, in order. The schema step runs first, then the objects step imports the tables: the shops and
# seeds reference them. The verify is not a step; run_install runs it last, through the startup module.
STEPS = (
    "schema",
    "objects",
    "buildings",
    "precheck",
    "identity",
    "fund_app",
    "counterparties",
    "currency",
    "ironworks",
    "market",
    "sawmill",
    "shop_float",
)

_PACKAGE = "empyre.install"


VERIFY = "startup"


def register() -> None:
    """Register every install step, and the verify, with bbsengine6; require registration. Idempotent.

    The verify (empyre.startup) runs through runmodule too, so it is registered here as well: the gate refuses any
    module that was not registered, and run_install reaches the verify after the steps.
    """
    bbs_module.register_steps(_PACKAGE, STEPS, "install")
    bbs_module.register_steps("empyre", (VERIFY,), "install")
