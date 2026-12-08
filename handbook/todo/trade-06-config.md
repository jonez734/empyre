# 06 Config keys and install seed

Status: done. Depends on: 03. Blocks: nothing.

## Config (zoid6.json, next to bank_accounts)

- [x] `"trade": {"counterparty": "barbarians_bank", "fee_percent": 0}`
- [x] `"ironworks"` gains `"counterparty": "ironworks_bank"` and `"fee_percent": 0`.
- [x] `trade_fee` in `empyre.json` is read only as a fallback when `trade.fee_percent` is absent. Note the removal
      date in the code: the release after this one.

## Install

- [x] `empyre --install` creates the counterparty accounts named in config (`barbarians_bank`, `ironworks_bank`) at
      zero if they are missing. A rerun changes nothing.
- [x] `--startup` checks that each counterparty account exists.

## Done when

- [x] Changing `trade.counterparty` routes the next trade to the new account (test with a fake bank).
- [x] A missing counterparty key falls back to the default and does not crash.
