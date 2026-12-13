# generic ensure_shop_record

Replaces the duplicated IronWorks and market blocks in `startup/main.py` with one call per shop.
Depends on `bbsengine6/handbook/todo/shop-ensure-and-trade.md` (`ensure_shop`, committed).

Split of duties: bbsengine6's `ensure_shop` writes the shared record (shop.__shop). empyre creates the bank account
the shop trades through (bbsengine6 never creates accounts) and its own town row (empyre.__shop).

## Tests first

- [x] `ensure_shop_record` creates the account and the `empyre.__shop` row (test_shop_record_seed)
- [x] the shared record is written by bbsengine6 `ensure_shop` with the shop's account and module path
- [x] the shared record is written with no owner by default
- [x] the account is created before `ensure_shop` is called (FK order; test_ensure_shop_record_creates_its_account_first)
- [x] the account is committed before the install opens another connection
- [ ] a rerun changes nothing: relies on `on conflict do nothing`; needs the live DB to prove
- [ ] the `ironworks` call never writes a `market` row: the calls pass their own moniker; not separately tested

## Code

- [x] `ensure_shop_record(conn, moniker, location, bankaccount, modulepath) -> bool` in `startup/main.py`
- [x] it creates the account (zero, coins), calls bbsengine6 `ensure_shop`, then inserts the `empyre.__shop` row
- [x] `install_objects` calls it for `ironworks` and `market`
- [x] the dead `_work` helper and the duplicated block are removed
- [x] committed with explicit paths (64f5ab5 and earlier)

## Verify

- [x] no new failures against captures/baseline-failures-pre-startup-fix.txt
- [ ] the DB-backed install run is not verified: zoid6test has no empyre schema and opencode is not a superuser
