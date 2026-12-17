# Sawmill: building, seed, cap, and production

Status: implementation complete; deferred work remains below. The Market Shop and lumber catalog are in `market.md`.

## Decisions (do not revisit)

- **Building model.** A building has a moniker, a kind (`sawmill`), a location (`mainland` or `island:<name>`), a
  `bankaccount` (references `bank.__account`), and an `ownermoniker` that is null by default. A building does not need an
  owner.
- **Account.** Every building has its own bank account, created with the building, currency `coins`, unowned. Moniker
  follows the bank rule: letters, digits and underscores only (`name`, or `name:suffix` with one colon). Colons are not allowed
  twice, so the sawmill is `sawmill_mainland_1` (the bank refused `sawmill:mainland:1`).
- **Seed.** One sawmill at install, unowned, at `mainland`. One transaction: debit `bank.building_seed_credits` (3,333)
  credits from `zoid6_bank`, credit `credits x bank.credit_to_coin_rate` (3) = 9,999 coins to the building account.
- **Cap.** One sawmill per owner per island. Enforced by refusing the build, never by destroying a building. Bigger islands
  may hold more buildings later, so the per-island value is revisited with island size (recorded here as a note).
- **Mainland.** Uncapped for now.
- **Production (single step).** A sawmill buys 2 logs (timber) from the `market` shop with its own account and adds 1 lumber
  to the market's storage. One transaction, through the shared shop path, so both ledger rows carry `shopmoniker`
  (`shop_purchase` on the sawmill's side, `shop_sale` on the market's side).
- **Not in this stage:** trees to logs; stables and ships from lumber (deferred todos at the end).

## Config (`empyre.json`)

| Key | Value | Code default |
|---|---|---|
| `bank.credit_to_coin_rate` | 3 | 3 |
| `bank.building_seed_credits` | 3333 | 3333 |
| `buildings.sawmill.input` | `{"timber": 2}` | same |
| `buildings.sawmill.output` | `{"lumber": 1}` | same |
| `buildings.sawmill.cap_per_owner_per_island` | 1 | 1 |

The `zoid6.json` override for `empyre` keys is in `player-location.md`. It applies to these keys too.

## Lumber (`RESOURCES`)

- `lumber`: singular `board`, plural `boards`, `ship: "cargo"`, default 0, `price` 60, `buyprice` 30. Set in the market
  todo; the sawmill reads it.

## Steps

### 1. Config keys

- [x] `empyre.json`: add `bank` and `buildings` sections with the values above.
- [x] `src/empyre/`: read `bank.credit_to_coin_rate` and `bank.building_seed_credits` through `get_section` with the defaults.
  Test: a missing key uses the default (3 and 3333).
- [x] Test: a config file with a different rate changes the seed coins (for example rate 4 gives 13,332 coins).

### 2. Replace the hard-coded rate

- [x] `src/empyre/town/naturaldisasterbank.py:35`: replace `exchangerate = 3` with the config value.
- [x] Test: the disaster bank's exchange uses the configured rate.

### 3. Building table

- [x] `src/empyre/sql/__building.sql`: `empyre.__building` (moniker citext primary key, kind text, location text,
  `bankaccount` citext references `bank.__account(moniker)`, `ownermoniker` citext nullable references `engine.__member(moniker)`,
  `datecreated`, `dateupdated`). Grants as the other empyre tables.
- [x] `src/empyre/sql/building.sql`: `empyre.building` view with the owner's timezone (`currentmember.tz`), following
  `player.sql`'s pattern.
- [x] Add both to `startup/main.py` CLASSES (table first, then view), and add a `test_sql_split` pin for the split.
- [x] Test: a building with no owner is accepted; an owner that is not an engine member is refused by the foreign key.

### 4. Lumber resource

- [x] `src/empyre/player.py` `RESOURCES`: add `lumber` (see the market todo). Test that `getresource("lumber")` returns
  `board`/`boards`.

### 5. Seed (install)

- [x] `src/empyre/bank_install.py::create_sawmill(args, pool=None, conn=None)` delegates to `building.seed_from_pool`;
  `src/empyre/install/sawmill.py` passes the install's caller-owned `conn`. The seed ensures
  `sawmill_mainland_1` (currency `coins`, unowned), debits the configured credits from `zoid6_bank`, and writes the
  `empyre.__building` row (kind `sawmill`, location `mainland`, owner null) in the same transaction.
- [x] Call it from `install.py` after the counterparty accounts and before `--startup` verify.
- [x] Test: the sawmill exists at mainland with no owner; its account holds 9,999 coins; `zoid6_bank` is debited 3,333 credits.
- [x] Test: a rerun changes nothing (idempotent): no second sawmill, no second debit.
- [x] Test: if `zoid6_bank` has too few credits, the seed is refused and nothing is written (rollback).

### 6. Build rule (cap)

- [x] Add `empyre/building.py` (or `buildings/lib.py`) with `can_build(conn, owner, kind, location)`: refuse a second sawmill
  for the same owner on the same island. Returns a refusal message or None.
- [x] Mainland: uncapped. Test: two owned sawmills at mainland both build.
- [x] Unowned buildings do not count toward anyone's cap. Test: an unowned sawmill on an island does not block an owner's build there.
- [x] Test: the second build for the same owner and island is refused, and nothing is written.
- [x] Test: the same owner may build one sawmill on each of two islands.

### 7. Production (the shared API)

- [x] Add `empyre/sawmill.py` with `produce(args, building, pool, config)`. One transaction (built as `sawmill.py`, not `buildings.py`):
  1. take the recipe's inputs: buy them from the `market` shop with the building's account, using `bbsengine6.shop` stock
     `check`/`apply` under `lock`, and `trade_core.transact` for the coin legs, tagged `shopmoniker = market`;
  2. add the outputs to the market's `shop.__shop_storage` row for each output item.
- [x] Refuse with nothing changed if: the market has too little timber; the building's account is short of coins; the
  market has no lumber row. Test each refusal, and that the account and the stock are unchanged afterwards.
- [x] Test: a successful run moves 2 timber out of the market, 1 lumber into it, and pays the price from the sawmill account.
- [x] Test: both ledger rows carry `shopmoniker = 'market'` (`shop_purchase` and `shop_sale`).
- [x] Test: the recipe comes from `empyre.json`, so changing the input count changes the purchase.

### 8. Wiring

- [x] Decide when `produce` runs for the first time. For this stage it is a direct call (a test and a sysop action); no turn
  process yet. Record the decision in this file.
- [x] Add a sysop-only entry to produce one batch (`sawmill.sysop_batch`). Test: a non-sysop is refused.

### 9. zoid6.json override

- [x] Add the `empyre` override reader in `buildings.py` (shared with `player-location.md`). Test: an override in `zoid6.json` wins over `empyre.json`,
  and a missing override falls back. NOTE: zoid6.json (zoid6 repo) has no `empyre` section yet; add one there when the values need
  overriding. Not changed in this repo.
- [x] Resolve the packaged `zoid6.json` through `zoid6.api.handler.get_bundled_config_path()` instead of `zoid6.__file__`.
  Namespace-package installs may have `__file__ is None`; this caused `empyre --install` to fail in the Sawmill seed while
  reading `building_seed_credits`. Regression coverage: `test_packaged_zoid6_config_does_not_depend_on_package_file`.
- [x] After deploying the packaged-config fix, `empyre --install` completes successfully.

### 10. Checks

- [ ] Full empyre suite before each commit. The nine pty failures remain the only expected failures.
- [ ] Full bbsengine6 suite before each commit.
- [ ] Nothing pushed.

## Deferred (own todos, saved later)

- [ ] `handbook/todo/stables-ships-from-lumber.md`: building stables and ships from lumber, and the cost rule that goes with it.
- [ ] `handbook/todo/trees-to-logs.md`: converting trees to logs for an island's timber.
- [ ] Revisit the per-island cap when islands differ in size ("bigger islands can have more buildings").

## Rehearsal on zoid6test (done)

- Backup: `backups/zoid6test-sawmill-pre-seed.sql` (empyre, bank, shop schemas).
- Table and view created from `__building.sql` and `building.sql`; foreign keys confirmed (account to `bank.__account`, owner to `engine.__member`).
- `create_sawmill` wrote `sawmill_mainland_1`: unowned, at mainland, account in `coins` holding 9,999, and debited 3,333 credits
  from `zoid6_bank`. A rerun reported "already exists" and changed nothing.
- Found and fixed: `get_or_create` made the sawmill account `credits` (the bank default). The seed now creates it as `coins`
  in the same transaction, with a test.

## Live run (done)

- Backup: `backups/zoid6-sawmill-pre-seed.sql` (empyre, bank, shop schemas), taken before any change.
- `empyre.__building` and `empyre.building` created from the rehearsed SQL. `opencode` has CREATE on the `empyre` schema, so the
  objects are owned by `opencode`; the other `empyre` tables are owned by `zoid6`. Recorded, not changed.
- `create_sawmill` on live: `sawmill_mainland_1`, unowned, mainland, account `coins` holding 9,999; `zoid6_bank` debited 3,333
  credits (9,900,000 to 9,896,667). The rerun reported "already exists" and changed nothing; the building count stays at 1.

## First live batch (done)

- Backup: `backups/zoid6-sawmill-batch-pre-run.sql` (empyre, bank, shop), taken before the run.
- Before: market timber 1,000, lumber 0; sawmill 9,999 coins; barbarians_bank 0.
- `sawmill.sysop_batch(sysop=True)` on live: produced 1 lumber for 50 coins.
- After: market timber 998, lumber 1; sawmill 9,949; barbarians_bank 50.
- Both ledger rows tagged `shopmoniker = market` (`shop_purchase` and `shop_sale`, 50 each).

## Incident: duplicate seed on the install (resolved)

- The first seed (2026-12-09 23:05) wrote the sawmill account and its `building_seed` rows, but the building table did not yet
  exist, so no building row was written.
- Jam's `--install` (2026-12-10 14:25) created the table, found no building row, and seeded again: a second 3,333 credits from
  `zoid6_bank` and 9,999 coins into the same account (account 9,949 to 19,948).
- Reversed in one transaction, with a backup (`backups/zoid6-sawmill-double-seed-pre-fix.sql`): `zoid6_bank` 9,893,334 to
  9,896,667, sawmill 19,948 to 9,949, and the duplicate `building_seed` rows removed. Only the original seed's rows remain.
- The building row (created 14:25) is the one the install wrote; the guard now finds it, so a rerun reports "already exists".
- Open: the first seed should have written the building row. The seed now writes the building row and the account in one
  transaction, so this gap is closed for new installs. Check the seed writes the building row on any database where the table
  is created after the account.

## Second duplicate seed (resolved)

- Rows 348 and 349 (14:27 today) were a second seed by the install, after the first reversal. Reversed the same way, with
  backup `backups/zoid6-sawmill-double-seed-2-pre-fix.sql`: pool 9,893,334 to 9,896,667, sawmill 19,948 to 9,949.
- Cause: the guard checked only the building row. Deleting that row (as planned) would have allowed another seed.
- Fix: the guard now refuses when the building row, the sawmill's account, or a `building_seed` ledger row exists. Test:
  `test_a_seed_is_refused_when_the_sawmill_was_already_seeded_even_without_its_building_row`.
- Live check: a rerun reports "already exists" and changes nothing.
