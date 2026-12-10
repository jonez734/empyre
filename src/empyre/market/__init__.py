"""The barbarian market (handbook/todo/market.md, sawmill.md).

The module contract is init, access, buildargs and main, exported here from main.py so ``runmodule`` finds them. The seed
(create_market) is imported from ``empyre.market.seed``; it is not part of the contract.

Note: ``main`` below is the function, not the submodule. Import the submodule with
``importlib.import_module("empyre.market.main")``.
"""

from .main import access, buildargs, getprices, init, main

__all__ = ["access", "buildargs", "getprices", "init", "main"]
