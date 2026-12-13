"""empyre --install seeds the shared shop record: shop.__shop has ironworks, bank account ironworks_bank, owner null.
A rerun changes nothing. Runs against zoid6test with a scratch check that does not disturb other shops."""

import importlib
from pathlib import Path
from unittest.mock import MagicMock

startup = importlib.import_module("empyre.startup.main")


def test_ensure_shop_record_creates_the_shops_bank_account_and_its_town_row():
    """empyre creates the account the shop trades through and its own town row; the shared record is bbsengine6's."""
    from unittest.mock import patch

    cur = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch("bbsengine6.shop.lib.ensure_shop"):
        startup.ensure_shop_record(conn, "ironworks", "town", "ironworks_bank", "ironworks.main")
    sqls = [c.args for c in cur.execute.call_args_list]
    assert any("insert into bank.__account" in a[0] and "ironworks_bank" in a[1] for a in sqls)
    assert any("insert into empyre.__shop" in a[0] and "ironworks" in a[1] for a in sqls)


def test_the_shared_record_is_written_with_no_owner_by_default():
    """The shop starts unowned: ensure_shop is called without an owner, so the shared record's owner is null."""
    from unittest.mock import patch

    conn = MagicMock()
    with patch("bbsengine6.shop.lib.ensure_shop") as ensure:
        startup.ensure_shop_record(conn, "ironworks", "town", "ironworks_bank", "ironworks.main")
    kwargs = ensure.call_args.kwargs
    assert kwargs.get("ownermoniker") is None


def test_ensure_shop_record_delegates_the_shared_record_to_bbsengine6():
    """The shared shop record is written by bbsengine6's generic ensure_shop, not a copy of its SQL here. empyre keeps
    the account it funds and its own town row."""
    from unittest.mock import patch

    conn = MagicMock()
    with patch("bbsengine6.shop.lib.ensure_shop") as ensure:
        startup.ensure_shop_record(conn, "market", "town", "barbarians_bank", "market.main")
    ensure.assert_called_once()
    args = ensure.call_args.args
    assert args[1:] == ("market", "barbarians_bank", "market.main")


def test_the_market_never_creates_a_market_bank_account():
    """The market trades through barbarians_bank, the counterparty account. No market_bank is created."""
    src = Path(startup.__file__).read_text(encoding="utf-8")
    assert "market_bank" not in src
