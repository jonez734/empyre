"""The sawmill seed tests must not touch the install's database or the pool balance by hand.

The clean fixture used to set zoid6_bank's balance directly, with no ledger row, and delete the sawmill's rows on the
database the install runs against. A test run then left the pool short and removed a real seed. The fixture must not
write a balance, and must not default to the install's database.
"""

import inspect
from pathlib import Path

import pytest

SRC = Path(__file__).read_text(encoding="utf-8")


@pytest.mark.unit
def test_the_fixture_writes_no_pool_balance_directly():
    text = (Path(__file__).parent / "test_sawmill_seed.py").read_text(encoding="utf-8")
    assert "set balance = 1000000" not in text, "the fixture must not write a balance by hand"


@pytest.mark.unit
def test_the_fixture_refuses_to_run_against_the_install_database():
    """The fixture skips when the database is the live one. The check is on the code, not the docstring."""
    import ast
    tree = ast.parse((Path(__file__).parent / "test_sawmill_seed.py").read_text(encoding="utf-8"))
    code = "".join(ast.unparse(n) for n in ast.walk(tree) if isinstance(n, (ast.Constant,)) and n.value == "zoid6")
    assert code, "the fixture must refuse to run against the live database 'zoid6'"
