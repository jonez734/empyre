"""empyre --install brings the bank and shop objects up itself, so a reset needs only the drops.

It runs checkbank (the bank schema and the shop objects) before the empyre class step, and refuses clearly when the zoid6
pool is missing, rather than failing deep in the seeds.
"""

import inspect

from empyre import __main__ as em


def test_the_install_ensures_the_bank_and_shop_objects_before_empyre_objects():
    """The schema step creates the schema, then the objects step creates the empyre objects. Both run after the bank and
    shop objects are ensured, which happens before the first runmodule. The verify is not an install step."""
    from empyre import install

    assert install.STEPS[0] == "schema"
    assert install.STEPS.index("schema") < install.STEPS.index("objects")
    assert "startup" not in install.STEPS
    src = inspect.getsource(em.run_install)
    assert src.index("_ensure_bank_and_shop") < src.index("install_pkg.register()")


def test_the_install_checks_the_zoid6_pool_before_seeding():
    """The pool precheck is the first step that writes nothing: it runs before fund_app and every seed."""
    from empyre import install

    assert install.STEPS.index("precheck") < install.STEPS.index("fund_app")


def test_the_pool_check_refuses_when_zoid6_has_not_issued_the_pool():
    from unittest.mock import MagicMock, patch
    fake = MagicMock()
    fake.get_balance.return_value = 0
    with patch("bbsengine6.bank.BankService", return_value=fake):
        assert em._require_zoid6_pool(MagicMock(), conn=None) is False
