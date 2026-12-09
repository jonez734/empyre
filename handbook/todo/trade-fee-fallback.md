# Remove the trade_fee fallback in the next release

Status: open, low priority. The fallback is kept so older config keeps working.

Facts:
- `trade_config.py` reads the trade fee from the new config keys and falls back to the old `trade_fee` key.
- `zoid6.json` now carries the `trade` block and the `ironworks` counterparty and fee (`4958319`).

- [ ] Confirm every deployed `zoid6.json` has the new keys (`trade` and `ironworks.fee_percent`).
- [ ] Remove the `trade_fee` fallback in `trade_config.py`.
- [ ] Update the config-key tests (`test_trade_config_keys.py`) to pin the new keys only.
- [ ] Ship in the next release, after the deploy check above.
