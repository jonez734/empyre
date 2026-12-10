"""Step 6: the trade and ironworks counterparty and fee keys, and the install's counterparty accounts.

The config keys are read through trade_config (for trade()) and ironworks_seed (for the shop). A missing key falls back
to today's behaviour. The install creates each counterparty account at zero, once.
"""

import importlib
import json
from unittest.mock import MagicMock, patch

trade_config = importlib.import_module("empyre.trade_config")
ironworks_seed = importlib.import_module("empyre.town.ironworks.seed")
bank_install = importlib.import_module("empyre.bank_install")


def _cfg(tmp_path, data):
    p = tmp_path / "zoid6.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return str(p)


def test_trade_counterparty_is_read_from_config(tmp_path):
    assert trade_config.counterparty(_cfg(tmp_path, {"trade": {"counterparty": "shipyard_bank"}})) == "shipyard_bank"


def test_trade_counterparty_defaults_to_the_barbarians_when_absent(tmp_path):
    assert trade_config.counterparty(_cfg(tmp_path, {})) == "barbarians_bank"


def test_trade_counterparty_defaults_when_blank_or_not_a_string(tmp_path):
    assert trade_config.counterparty(_cfg(tmp_path, {"trade": {"counterparty": ""}})) == "barbarians_bank"
    assert trade_config.counterparty(_cfg(tmp_path, {"trade": {"counterparty": 7}})) == "barbarians_bank"


def test_trade_fee_percent_is_read_from_config(tmp_path):
    assert trade_config.fee_percent(_cfg(tmp_path, {"trade": {"fee_percent": 5}})) == 5.0


def test_trade_fee_percent_is_none_when_absent_so_the_old_argument_is_used(tmp_path):
    assert trade_config.fee_percent(_cfg(tmp_path, {})) is None


def test_the_ironworks_counterparty_and_zero_fee_are_config_keys(tmp_path):
    p = _cfg(tmp_path, {"ironworks": {"counterparty": "ironworks_bank", "fee_percent": 0}})
    assert ironworks_seed.counterparty(p) == "ironworks_bank"
    assert ironworks_seed.fee_percent(p) == 0.0


def test_the_ironworks_fee_defaults_to_zero_when_absent(tmp_path):
    assert ironworks_seed.fee_percent(_cfg(tmp_path, {})) == 0.0


def test_the_install_creates_each_counterparty_account_once(tmp_path):
    svc = MagicMock()
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        bank_install.create_counterparty_accounts(MagicMock(), config=_cfg(tmp_path, {}))
    names = [c.args[0] for c in svc.account.get_or_create.call_args_list]
    assert "barbarians_bank" in names
    assert "ironworks_bank" in names
    assert all(c.args[1] == 0 for c in svc.account.get_or_create.call_args_list)


def test_changing_the_trade_counterparty_routes_the_next_trade_there(tmp_path, monkeypatch):
    """trade() reads the counterparty from the config file at each trade. Editing the file changes the next trade."""
    from empyre import lib
    p = tmp_path / "zoid6.json"
    monkeypatch.setattr(trade_config, "_zoid6_path", lambda: str(p), raising=False)
    p.write_text(json.dumps({"trade": {"counterparty": "first_bank"}}), encoding="utf-8")
    assert lib._trade_counterparty(MagicMock()) == "first_bank"
    p.write_text(json.dumps({"trade": {"counterparty": "second_bank"}}), encoding="utf-8")
    assert lib._trade_counterparty(MagicMock()) == "second_bank"


def test_a_configured_trade_fee_overrides_the_trade_fee_argument(tmp_path, monkeypatch):
    """Config wins over the one-release trade_fee argument: a set trade.fee_percent is used, not the argument."""
    from argparse import Namespace
    from empyre import lib
    p = tmp_path / "zoid6.json"
    monkeypatch.setattr(trade_config, "_zoid6_path", lambda: str(p), raising=False)
    p.write_text(json.dumps({"trade": {"fee_percent": 0}}), encoding="utf-8")
    assert lib._trade_fee_percent(Namespace(trade_fee=10)) == 0
    p.write_text(json.dumps({}), encoding="utf-8")
    assert lib._trade_fee_percent(Namespace(trade_fee=10)) == 10
