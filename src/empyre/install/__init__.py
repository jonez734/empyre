"""The empyre install, one module per step. Each step runs through libempyre.runmodule with the install's connection.

Each step module provides init, access, buildargs and main(args, **kwargs) -> bool. main reads conn from kwargs and uses
only that session. A step returns False on failure and writes nothing partial.

STEPS is the fixed, ordered list of step names. register() registers every step with bbsengine6 and turns on the
registration gate, so runmodule refuses any install step that was not registered. Names come from this list only,
never from input.
"""

from bbsengine6 import module as bbs_module

# The install's steps, in order. The schema step (startup, the object import) runs first: the shops and seeds reference
# the tables it creates. The verify is not a step; run_install runs it last, through the startup module.
STEPS = (
    "schema",
    "startup",
    "precheck",
    "identity",
    "fund_app",
    "counterparties",
    "currency",
    "iron_works",
    "market",
    "sawmill",
    "shop_float",
)

_PACKAGE = "empyre.install"


def register() -> None:
    """Register every install step with bbsengine6 and require registration. Idempotent."""
    bbs_module.register_steps(_PACKAGE, STEPS, "install")
