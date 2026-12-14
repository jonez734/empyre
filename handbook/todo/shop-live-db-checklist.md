# shop changes: live database checklist (run by jam or zoid6, not opencode)

> **Superseded for the install run:** use `install-steps-live-checklist.md`. This file keeps the shop migration steps as history.

opencode cannot read the bank and shop tables, cannot use sudo, and is not a superuser, so these steps are not run
here. Each is written so it can be checked and reversed.

## Before anything

- [ ] take a backup of the `empyre`, `shop` and `bank` schemas: `pg_dump -Fc -n empyre -n shop -n bank zoid6 > zoid6-pre-shop-town.dump`

## 1. Shared record for each town shop (bbsengine6 ensure_shop, via empyre install)

- [ ] confirm `ironworks` and `market` exist in `shop.__shop` (`select moniker, bankaccount from shop.__shop;`)
- [ ] if missing, run `empyre --install` as a superuser (the `ironworks` and `market` install steps write both, through `ensure_town_shop`; `ensure_shop_record` was removed in 4d5bde4)

## 2. The town row references the shared record

- [ ] run `src/empyre/sql/migrate_shop_town_references_shop.sql` (refuses, with a message, if a town row has no shared record)
- [ ] `\d empyre.__shop` shows the FK `fk_empyre_shop_shop` and only moniker, location, datecreated
- [ ] `select * from empyre.shop;` returns the ironworks and market rows with bankaccount, ownermoniker, status

## 3. Verify

- [ ] `empyre --startup` reports no missing items
- [ ] the Iron Works buy, sell and price-change refusal work in the game (the DB-backed tests in
      `src/tests/test_ironworks_price_race.py`, `test_ironworks_one_transaction.py`, `test_ironworks_generic_db.py`
      run against zoid6test once it has an empyre schema)

## Reverse

- [ ] if the view or FK misbehaves: restore the `empyre` schema from the step-0 dump

## Separate, already noted

- [ ] casino `casino_bank` currency to `tokens` (see `handbook/todo/casino-tokens-accounts.md`)
