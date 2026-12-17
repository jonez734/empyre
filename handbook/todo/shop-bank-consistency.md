# Consistent Shop and Bank transactions

Status: completed. User authorized upgrading the shared bbsengine6 Shop and
Bank code as needed.

## Goal

Use the shared `bbsengine6.shop` and `bbsengine6.bank.BankService` paths
consistently for Empyre's Market, Sawmill, and Iron Works, while preserving the
Market's existing holding-scaled prices and the fixed shop prices used by
other operations.

## Decisions and contracts

- Shop records (`shop.__shop`) are the authority for each shop's bank account.
  Runtime trade code must read the account through
  `bbsengine6.shop.record.bank_account`, not duplicate account names.
- The Market keeps both price models: its player menu remains holding-scaled;
  its fixed shop item prices remain available for production and shop stock.
- Stocked Market commodities and Realtor Advice offers use `bbsengine6.shop.trade` and shared shop storage; Realtor prices stay
  holding-scaled. `land` is intentionally not stocked and remains a bank-backed Market exchange without a stock row.
- Sawmill production consumes and produces shared shop stock and moves coins
  through the Empyre transaction core/BankService in the same transaction.
- Iron Works uses shared Shop price/stock rules and BankService in one
  transaction. Its fee comes from the Iron Works config, and its counterparty
  comes from its Shop record.
- Player inventory changes must survive normal load/save cycles and refresh
  the active in-memory Player before later saves.
- Shop float is funded once from `empyre_bank` by the existing install step;
  no new or repeated float is introduced here.

## Work plan

- [x] Inspect Market, Sawmill, Iron Works, Shop, BankService, install, and test
      flows; check repository status before editing.
- [x] Add an optional context-sensitive price resolver to
      `bbsengine6.shop.trade`; retain item-open checks, stock locking, and
      confirmed-price refusal behavior.
- [x] Add a reusable Empyre player-JSON resource stock adapter and no-op stock
      adapter to `empyre.trade_core`.
- [x] Register `cannonballs` in `player.RESOURCES` so Iron Works inventory is
      represented by the canonical Player model and is not lost by later saves.
- [x] Preserve data-driven Shop-only resource keys during Player hydration and
      saves; keep unknown-resource rejection as the default setter behavior.
- [x] Add a Market transaction path using shared shop trade/stock and
      BankService, preserving scaled pricing and treating land as unstocked.
- [x] Read Market and Iron Works counterparties from Shop records at runtime;
      use their configured account values when creating Shop records.
- [x] Make Sawmill resolve the Market counterparty from the Market Shop record.
- [x] Lock all Sawmill recipe stock rows in sorted order before the first BankService leg.
- [x] Apply the configured trade fee to Sawmill Market purchases, consistently with the Market.
- [x] Make Iron Works use its configured fee and Shop-record account; reject
      selling more items than the player owns and refresh the active Player.
- [x] Refresh the Market's current holding/price after a stale quote, allowing
      the player to retry at the recalculated price.
- [x] Use merge-only Player saves for Market adjustments, preserving unrelated
      resource keys changed by another session.
- [x] Isolate Iron Works owner/transaction and Sawmill integration tests with
      scratch Shop/item/account data or restore snapshots; do not delete or
      overwrite installed Shop rows.
- [x] Bump bbsengine6's API version and Empyre's minimum dependency for
      `shop.trade(price_resolver=...)`.
- [x] Update/extend tests for Market buy/sell, scaled-price races, finite stock,
      account movements, bank refusals, land exchange, and active-player refresh.
- [x] Update resource/shop/bank specs and existing tests affected by the new
      canonical cannonball resource and account resolution.
- [x] Run focused and broad suites: all 104 bbsengine6 Shop tests and 2,011
      Empyre tests pass (2 skipped, 2 expected failures). Excluded 21
      unrelated/environment cases: PTY launch tests and role tests requiring
      the Casino schema.
- [x] Review final diffs and working-tree status; do not stage or commit unless
      explicitly requested.

## Test expectations

- A Market purchase decreases Market stock, increases the player's resource,
  debits the player account, credits the configured Market account, and writes
  Shop-tagged ledger rows atomically.
- A Market sale does the inverse and is refused without changing stock,
  holdings, or balances if the player lacks the item or the Market account
  cannot pay.
- A Market quote that changes after confirmation is refused before any money
  or stock moves, refreshes the player's quote and holding, and permits a retry.
- A land trade uses the same bank and ledger path but creates or requires no
  Market item/stock row.
- A Sawmill batch continues to buy input and add output to Market stock while
  charging the Sawmill account and crediting the Market account atomically;
  all stock locks precede bank-account locks, and configured trade fees apply.
- Iron Works buy/sell retains its price-race protection, applies configured
  fees/counterparty, refuses overselling, and leaves no partial writes on bank
  refusal.
- A successful Iron Works trade refreshes the active Player's coins and
  resource value, including cannonballs, before subsequent Player saves.
- Shop-only item keys outside `RESOURCES` remain loadable and saveable with
  generic resource labels; the Player setter accepts new keys only when the
  caller explicitly opts in.

## Follow-up: Building / Shop split and Iron Works module consolidation

Status: completed.

### Architecture decisions

- Every **Empyre** Shop is a Building with an optional Shop capability. This
  does not impose Empyre's Building model on other games using bbsengine6 Shop.
- Add a singular `empyre.building` API over `empyre.__building` for entity and
  account lifecycle. Keep plural `empyre.buildings` for recipes, caps, and
  configuration rules.
- `empyre.__building` is the canonical Empyre record for kind, location, owner,
  and bank-account identity. A Shop-enabled Building also has the shared
  `shop.__shop` commerce record and the Empyre `empyre.__shop` menu binding.
- The Shop record's bank-account and owner fields remain synchronized
  compatibility references required by bbsengine6 Shop APIs; Empyre routes
  account/owner changes through the Building API and startup verifies equality.
- `empyre.__shop.location` remains the Shop menu/routing location; it is
  distinct from the Building's game-world location and must not be blindly
  replaced or dropped.
- Sawmill is a Building without a Shop capability. Market and Iron Works are
  Buildings with Shop capabilities. Use kinds `sawmill`, `market`, and
  `ironworks`; support `mainland` and `town` locations as well as islands.
- One bank account is associated with each Building. Sawmill's configured seed
  remains a one-time transfer from `zoid6_bank`; Market/Iron Works floats remain
  one-time transfers from `empyre_bank`. Never create or fund a second account
  for the Shop extension.
- Keep `ironworks.main` as the stable runmodule entry point for the terminal UI.
  Consolidate Iron Works into `main.py` (TUI), `service.py` (UI-neutral
  operations), and `seed.py` (install/catalog configuration). Do not rename the
  existing pure-rule `lib.py` to `service.py`; fold its rules into the new
  service module, then remove `lib.py` after callers are migrated.

### Work plan

- [x] Audit every consumer of `empyre.__building`, `empyre.__shop`,
      `shop.__shop`, `cannonball_db.py`, `info.py`, `lib.py`, `main.py`,
      `prompt.py`, `seed.py`, and `string_menu.py`; record public entry points,
      install order, and Shop office/owner writes.
- [x] Specify the singular `empyre.building` API and its transaction contract:
      ensure/get/list, owner updates, account lookup, and exactly-once seed
      funding. Keep DB writes on the caller's connection.
- [x] Add idempotent migrations linking each `empyre.__shop` row to an
      `empyre.__building` row; preserve Shop menu location separately from the
      Building's game-world location.
- [x] Add consistency operations that use the Building as canonical for shared
      Shop account/owner references and reject mismatches instead of silently
      selecting conflicting values.
- [x] Update Shop owner/office flows so changes go through the Building API
      and synchronize the shared `shop.__shop` reference in the same transaction.
- [x] Refactor `bank_install.create_sawmill` through the Building API while
      preserving its pool debit, coin conversion, account creation, idempotency,
      legacy-account adoption, and rollback behavior.
- [x] Use bbsengine6's `database.query`/`database.execute` for reads and locked
      SQL, and `database.insert`/`database.update` for Shop, Building, and Bank
      writes; preserve the caller's connection and transaction boundaries.
- [x] Add a Building install/migration step after object creation to backfill
      existing Market and Iron Works Building rows from their shared Shop
      records before enforcing the Shop-to-Building foreign key.
- [x] Update Market and Iron Works install steps to ensure Building records
      before Shop records, sharing the Building's account; retain the existing
      one-time Shop-float step and make it fund that same account.
- [x] Update Market, Sawmill, and Iron Works runtime account/owner reads to use
      the Building API; keep Shop price, inventory, and trade operations in
      `bbsengine6.shop` and all coin movement in `BankService`.
- [x] Refactor Iron Works database operations and pure rules from
      `cannonball_db.py`, `lib.py`, and data-query portions of `info.py` into
      UI-neutral `service.py`. Return structured results/data; do not import
      terminal IO or prompt helpers there.
- [x] Keep Shop item seeding/catalog configuration in `seed.py`; resolve Shop
      counterparty and owner through the Building API and verify the shared
      Shop fields mirror the Building record.
- [x] Consolidate `prompt.py`, `string_menu.py`, and info presentation into
      `main.py`. Make it the TUI adapter over `service.py`; keep
      `ironworks.main` stable for existing Shop modulepath/runmodule routing.
- [x] Remove the old Iron Works modules after updating imports, tests, startup
      registration, and current documentation; preserve persisted modulepaths.
- [x] Extend startup verification for missing Building/Shop links, invalid
      locations, missing accounts, and mismatched owner/account references.
- [x] Add scratch-only tests for Building-only Sawmill, Building-plus-Shop
      Market/Iron Works, existing-data migration, repeated installs, Shop office
      owner changes, one-time seed/float funding, rollback, and account parity.
- [x] Add service-layer tests that run without terminal IO and prove a future
      UI can call catalog/quote/buy/sell/inventory/owner operations without
      importing `bbsengine6.io`; retain separate TUI interaction tests.
- [x] Update Building, Shop, Bank, install, startup, and Iron Works module docs;
      run focused tests, the broad Empyre suite, and shared bbsengine6 Shop tests.
- [x] Review all migrations and diffs; do not stage, commit, or deploy unless
      explicitly requested.

### Final verification

- [x] Focused Building/Shop/Bank/Iron Works set: 303 passed, 5 PTY cases
      deselected; Building/startup/Sawmill regression set: 35 passed.
- [x] Broad Empyre suite: 1,991 passed, 2 skipped, 2 expected failures; PTY
      tests deselected and `test_game_member_roles.py` excluded because the test
      database lacks the Casino schema/provisioned grants.
- [x] Shared bbsengine6 Shop/Bank/database suite: 370 passed.
- [x] No changes were staged or committed before the user requested commits; no
      live install/deploy was run.
