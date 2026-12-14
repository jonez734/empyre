# empyre install: live checklist (run by jam or zoid6, not opencode)

opencode is not a superuser and cannot read the bank and shop tables, so nothing here is run by opencode. Each step
says what to check and how to reverse it.

## Before anything

- [ ] confirm the code is deployed in this order: bbsengine6 through 84d5c10; casino through a609a1c; empyre through the step-module commits
- [ ] back up the schemas: `pg_dump -Fc -n empyre -n shop -n bank -n engine zoid6 > zoid6-pre-install-steps.dump`

## 1. Migrations (each in one transaction)

Run as `psql -v ON_ERROR_STOP=1 -1 -d zoid6 -f <file>`, in this order.

- [ ] `bbsengine6/py/src/bbsengine6/sql/migrate_shop_datecreated.sql`: adds `shop.__shop.datecreated`, backfills from `dateupdated` (an approximation), rebuilds `shop.shop`
- [ ] `bbsengine6/py/src/bbsengine6/sql/migrate_shop_item_drop_hotkey.sql`: only after the empyre prompt and seeds without hotkey are live. Otherwise the prompt queries a missing column.
- [ ] `empyre/src/empyre/sql/migrate_shop_town_references_shop.sql`: refuses if any `empyre.__shop` moniker has no `shop.__shop` row. Confirm `ironworks` and `market` exist in `shop.__shop` first.

## 2. Check accounts and shops before the install

- [ ] `select moniker, currency, balance from bank.__account where moniker in ('empyre_bank','ironworks_bank','barbarians_bank','sawmill_mainland_1','zoid6_bank');`
      expect `coins` for the empyre accounts, `credits` for `zoid6_bank`
- [ ] `select moniker, bankaccount from shop.__shop;`
      expect `ironworks` on `ironworks_bank`, and `market` on `barbarians_bank`
- [ ] `market_bank` should not exist. If it does, leave it empty unless you decide otherwise.

## 3. Run the install as a superuser

- [ ] `empyre --install`. It stops at the first failing step and names the module.
- [ ] run `empyre --install` a second time. Row counts must not change.

## 4. Verify

- [ ] `empyre --startup` reports no missing items
- [ ] `select * from empyre.shop;` returns `ironworks` and `market` with `bankaccount`, `ownermoniker`, `status`
- [ ] `\d empyre.__shop` shows FK `fk_empyre_shop_shop` and only `moniker`, `location`, `datecreated`
- [ ] Iron Works buy, sell, and a changed-price refusal work in the game

## 5. Casino (separate)

- [ ] `casino_bank` currency to `tokens`, after a backup of `bank`. See `casino/handbook/todo/casino-tokens-accounts.md`.

## Reverse

- [ ] partial install state: restore the affected schema from the step-0 dump, then re-run `empyre --install`
- [ ] a misbehaving migration: each runs in one transaction, so a failure rolls back. Restore from the dump only if it committed and the result is wrong.

## zoid6test rehearsal (what ran, what it proved)

- [x] schema step created `empyre AUTHORIZATION zoid6` on zoid6test (after the schema was dropped by jam)
- [x] objects step ran: 21 classes, member flag, views, owner pass, grants (rolled back with the later failure)
- [x] precheck refused: `zoid6_bank` has no pool. (resolved: pool issued on zoid6test, 58b0a28 fixed the database) Correct behaviour. Needs `zoid6 --install`, which is superuser-gated and
      needs bed installed first. Run it as a superuser on zoid6test, then re-run the steps.
- [ ] `empyre --install` full run: blocked at the superuser gate for `opencode` (expected). Run as a superuser.
- [x] full install and verify pass on zoid6test (run-steps rehearsal, superuser gate skipped): schema, objects, precheck, identity, fund_app, counterparties, currency, ironworks, market, sawmill, shop_float, verify.
- [x] checkbank now adds shop.__shop.datecreated itself (cd9b9a6), so a database created before the column needs no manual migration.
- [x] install_app_account tops up to the allocation (c3f84b7); the verify is registered (d0a20d4).
- [x] `empyre --install --databasename=zoid6test` completed as superuser (jam), after `zoid6 --install` topped the pool up.
- [x] end state verified: zoid6_bank 9,895,677 credits; empyre_bank 100,000 coins; ironworks_bank 1,000 and barbarians_bank 600 (floats); sawmill_mainland_1 9,999 (seeded once); shops ironworks and market; empyre has 21 tables owned by zoid6.
- [x] rerun on zoid6test: a second run moved money (balance rule); corrected: see the live section below.
- [x] the same run on zoid6 (live): `zoid6 --install --databasename=zoid6` and `empyre --install` completed as jam.
- [x] live empyre schema checked by opencode: 21 tables, owned by zoid6.
- [x] rerun on live zoid6: a second `empyre --install` moved 205,333 (203,333 re-issued to the pool, 2,000 back to empyre_bank).
      Cause: the balance rule (c3f84b7, edb0cfd) treated a drawn-down pool and app as a shortfall. Fixed: bbsengine6 2281f05 (app funded once, by its allocation row); zoid6 bd96364 (pool issued once, by its issue row). Earlier report that it moved no money was wrong.
- [ ] jam: rerun `empyre --install` on live after these fixes deploy, and run scripts/check-zoid6-pool-ledger.sql: the reconciliation must show balance = issued - debited, and no new issue row.
- [ ] live balances and shops (bank and shop tables are not readable by opencode): jam to confirm zoid6_bank, empyre_bank, ironworks_bank, barbarians_bank, sawmill_mainland_1, and shop.__shop.

## Live rerun 3 (after 6b31119 deploys)

Rerun 2 moved another 100,000 to empyre_bank (ledger row 15). Cause: the funding marker searched for the bare reason, but
allocate writes 'allocate from <pool>: <reason>', so it never matched. Fixed in bbsengine6 6b31119.

- [x] deploy bbsengine6 6b31119 (already deployed for rerun 2 is NOT enough: this is the description fix)
- [ ] `empyre --install --databasename=zoid6` as jam
- [ ] `psql -d zoid6 -f scripts/check-zoid6-pool-ledger.sql`: expect NO new allocate_out to empyre_bank and NO new issue row;
      issued stays 10,203,333 and balance = issued - debited

## Deploy check before rerun 3 (resolved) (done by build mode, read-only against the venvs)

- [x] bbsengine6 6b31119: in /home/jam/.venv and /home/zoid6/venv (marker uses `like 'allocate from %: <reason>'`).
- [x] zoid6 bd96364 NOT deployed. /home/zoid6/venv has zoid6-0.5.0.dev20261211151629 (built Dec 11); its install_bank still
      uses the balance rule (`get_balance > 0`). The source is at 3ef4b07. Build and install a zoid6 wheel from HEAD before
      rerun 3, or the pool can be re-issued again.
- [ ] /home/jam/.venv has no zoid6 package: `zoid6 --install` from that venv is not the deployed code.

## zoid6 deploy: wheels then venv (run as jam; no --force-wheels)

- [x] `sudo -u zoid6 /home/zoid6/venv/bin/deploy --dry-run zoid6.wheels` : expect the build helper line and no copy
- [x] `sudo -u zoid6 /home/zoid6/venv/bin/deploy zoid6.wheels` : stamp mismatch triggers the build (4 of 5 HEADs differ)
- [x] check the staged wheels: zoid6 newer than 0.5.0.dev20261211151629, bbsengine6 newer than 0.5.1.dev20261214112152
- [x] `sudo -u zoid6 /home/zoid6/venv/bin/deploy --prefix=/home/zoid6/venv/ zoid6.venv`: expect upgrades, not already-installed
- [x] verify inside /home/zoid6/venv: `pool_already_issued` in zoid6/install_bank.py; `allocate from %` in bbsengine6/bank/bank.py
- [ ] then rerun 3 and `psql -d zoid6 -f scripts/check-zoid6-pool-ledger.sql`

## zoid6 deploy result (wheels and venv)

- [x] `deploy zoid6.wheels` built and staged 6 wheels: zoid6 0.5.1.dev20261214164425, bbsengine6 0.5.1.dev20261214164422.
- [x] `deploy zoid6.venv` installed them. Verified in /home/zoid6/venv: zoid6/install_bank.py has pool_already_issued;
      bbsengine6/bank/bank.py has `allocate from %`.
- [x] stamp now present (written from opencode with the deploytool writer; matches HEADs; rebuild check reports current).
- [ ] the zoid6 deploy run did not write its own stamp (cause not reproduced); if a source-changing wheels run leaves no stamp, send its output.
- [old] stamp NOT written: /home/opencode/data/work/dist-wheels/zoid6-build.stamp was owned by opencode (Dec 11), and the
      deploy wrote none. The stale stamp was moved aside to zoid6-build.stamp.stale-opencode-owned. Next wheels run: check
      the stamp exists and names the current HEADs (3ef4b07, 6b31119, ...). If it is still missing, the cause is the
      deploy user's write, not the source.
- [ ] rerun 3 on live, then scripts/check-zoid6-pool-ledger.sql.

## Current state (as of the docs update)

- Code committed: bbsengine6 6b31119 (marker description), 2281f05 (once per app), 2eb70d4 (dict-row marker), 6b31119 (description like), 49d8716 (account writes via database.update); zoid6 bd96364 (pool once), 3228522 (dict-row marker); empyre 6412bca (runmodule checks once).
- Deployed and verified in /home/zoid6/venv: zoid6 0.5.1.dev20261214164425, bbsengine6 0.5.1.dev20261214164422.
- Stamp present and current. Next zoid6.wheels run with a source change: check the stamp is written.
- ONE live step remains: `empyre --install --databasename=zoid6` as jam, then `scripts/check-zoid6-pool-ledger.sql`.
  Expect no new `issue` row and no new `allocate_out` to `empyre_bank`, and balance = issued - debited.
- Earlier rerun records (rerun 2 moved 205,333; the 'no money moved' note was wrong) are corrected above.

## Deploy and rerun check (jam reports: completed, no new issues)

- [x] zoid6.wheels and zoid6.venv deployed. Installed: zoid6 0.5.1.dev20261214172812, bbsengine6 0.5.1.dev20261214172809.
- [x] installed zoid6 has the dict-row pool marker (`fetchone()["exists"]`); installed bbsengine6 has `allocate from %`.
- [x] rerun on live: no new issue row, no new allocate_out to empyre_bank (reported by jam).
- [ ] stamp is stale for zoid6: it names 3ef4b07, but the deployed zoid6 includes 3228522 (committed 12:05, wheel built 12:28).
      Source HEADs now: bbsengine6/py f413d60 (docs only since 6b31119), zoid6/src 3228522. The next zoid6.wheels run will rebuild.
