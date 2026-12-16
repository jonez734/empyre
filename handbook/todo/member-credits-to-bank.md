# Migrate legacy member credits to bank

**Status: IMPLEMENTED; live validation remains with jam/zoid6.** The helper and post-auth call are committed; the test
results and remaining live checklist are recorded below.

This migration moves the legacy `engine.__member.credits` value into a member's bank account once. It must run after
authentication, use the configured starting amount for zero-credit members, and be safe to retry.

## Decisions

- [x] Account name: use the exact member moniker. `member.getbalance_info()`, current member creation, and game bank calls
      use it. The console bank screen must be updated to use this same name; app accounts such as `empyre_bank` retain `_bank`.
- [x] zoid6 owns the new-member amount in its config: root `bank.starting_balance: 1000` in `zoid6.json`.
- [x] New member creation omits the legacy credits column entirely. It creates/funds the bank account using the configured
      starting amount instead.
- [x] `credits > 0`: add that amount to the bank, then set the legacy field to `NULL`.
- [x] `credits = 0`: allocate the configured starting amount from `zoid6_bank`, then set the legacy field to `NULL`.
- [x] `credits IS NULL`: treat the migration as complete. If the member account is unexpectedly missing, create it empty;
      don't issue money again.
- [x] If the pool is insufficient or a write fails, don't block login. Roll back, leave `credits` unchanged, log the issue,
      and retry on the next authenticated session.
- [x] bbsengine6 remains game-agnostic: it names no game, pool account, or credit amount. The authenticated caller passes
      the member moniker, bank account name, pool account, and configured amount.

## 1. Config: zoid6

- [x] Add root-level `bank.starting_balance: 1000` to `src/zoid6/data/zoid6.json`. Keep it distinct from
      `services.bank`, which controls the bank API service.
- [x] Confirm Bed loads zoid6's config and applies root `bank.starting_balance` through
      `bbsengine6.bank.configure()` (`bed.main._apply_bank_config`).
- [x] Add config tests for the key, value, and type validation.
- [x] The migration and member-add code use `bank.get_starting_balance()`; no `1000` literal in Python.

## 2. Generic bbsengine6 migration helper

- [x] Add a generic helper in bbsengine6, e.g. `member.migrate_legacy_credits(args, moniker, *, bank_account, pool_account,
      initial_amount, conn)`. It names no app or pool; the caller supplies them.
- [x] Require the caller's `conn`; open no second connection and commit nothing inside the helper.
- [x] Lock the member row before reading `credits`, so concurrent sessions cannot migrate it twice.
- [x] Ensure `bank_account` exists on `conn` with currency `credits` before a transfer.
- [x] Refuse an existing account whose currency is not `credits`; leave the member's legacy credits unchanged.
- [x] If `credits > 0`: call `BankService.add_funds(bank_account, credits, ...)`, then set `engine.__member.credits = NULL`.
- [x] If `credits = 0`: call `BankService.allocate(pool_account, bank_account, initial_amount, ...)`, then set
      `engine.__member.credits = NULL`.
- [x] If `credits IS NULL`: move no money; create a missing bank account at zero balance only.
- [x] The bank write and clearing `credits` happen in one transaction on the same connection. `credits = NULL` is the
      idempotence marker; a rerun after commit moves nothing.
- [x] Positive or zero credits are not cleared if the account write or allocation fails.
- [x] Tests cover positive, zero, NULL, negative/invalid, missing and existing account, currency mismatch, insufficient
      pool, rollback, and rerun. Pin ledger types, amount, description, and member moniker.
- [x] No hard-coded pool name or grant amount in bbsengine6.

## 3. Invoke after authentication

- [x] Do **not** put the per-member migration only in `bbsengine6.startup.main`: Empyre runs that startup before
      `session.open_session()` authenticates, so the member isn't known yet.
- [x] Invoke the generic bbsengine6 helper from Empyre's post-auth path (`session.open_session`) after successful
      `auth.authenticate()` and after the current member moniker is set.
- [x] Pass the authenticated member moniker, the current bank account name (exact member moniker),
      `bank.get_starting_balance()`, and the configured pool account (`zoid6_bank`) explicitly.
- [x] If the migration fails, log it and continue login with legacy credits unchanged; the next authenticated session
      retries it.
- [x] Tests prove it runs after auth, does not run on refused/anonymous auth, uses the caller's connection, and doesn't
      block login on a migration refusal.

## 4. Console bank account naming

- [x] Change `console.bank.personal_account_name(moniker)` from `<moniker>_bank` to the exact member moniker.
- [x] The member bank view, account ensure, and tab-completed account selection all use the exact moniker.
- [x] Keep app accounts (`zoid6_bank`, `<app>_bank`) distinct; sysop issue still targets an existing app account.
- [x] Update `handbook/specs/console.md` and the console bank tests to pin exact-moniker personal accounts.
- [x] Do not silently rename, merge, or delete existing `<moniker>_bank` rows; list them for jam/zoid6 to review separately.

## 5. New member creation no longer uses `credits`

- [x] In add mode, remove the `[C] Credits` prompt and omit `engine.__member.credits` from the INSERT (the nullable column
      remains NULL by schema default).
- [x] Keep the member's bank account name as the exact moniker, matching `getbalance_info()` and current game calls.
- [x] Create/fund that account through the bank API with `bank.get_starting_balance()` from the active config.
- [x] Keep member insertion and bank funding in the same transaction. On failure, roll both back.
- [x] Do not migrate or overwrite the legacy `credits` field in member edit mode except through the migration helper.
- [x] Tests pin that add doesn't prompt for or store legacy credits, and that the configured starting amount is credited
      once through the bank.

## 6. Config and money-safety tests

- [x] Test that zoid6's configured `starting_balance` is used for zero-credit migration; no literal amount in code.
- [x] Test that `allocate` refuses if the pool or member account is not `credits`.
- [x] Test that a failed/insufficient allocation leaves balances and `member.credits` unchanged.
- [x] Test that a positive-credit migration adds exactly the legacy value, even if the member account already has a balance,
      then clears `credits`.
- [x] Test that a zero-credit migration allocates exactly the configured amount once, then clears `credits`.
- [x] Test that `NULL` credits never causes a second grant.

## 7. Verify and docs

- [x] Run focused member, bank, console add-member, and authentication/session tests.
- [x] Empyre suite: 38 failure IDs, no new IDs against the saved baseline.
- [x] bbsengine6 suite: full run had 14 IDs. The 8 known failures remain; 6 invite tests are order-dependent (all 6 pass
      when run alone). `test_invite` also has 2 integration cases that fail alone because casino.__table is absent in this
      test database. No failure is in the new migration/helper tests.
- [x] Document that `engine.__member.credits` is legacy and `NULL` means migration complete.
- [x] Document the zoid6 `bank.starting_balance` config key and the post-auth invocation point.
- [x] Commit by concern, explicit paths; don't commit database dumps or deploy artifacts.

## 8. Live database checklist (jam/zoid6, not opencode)

- [ ] Back up `engine` and `bank` before the live run.
- [ ] Deploy the zoid6 config with `bank.starting_balance: 1000` and the bbsengine6/Empyre changes.
- [ ] Test one legacy member with positive credits: exactly the legacy amount reaches the bank once; `credits` becomes NULL.
- [ ] Test one member with zero credits: the configured amount moves from `zoid6_bank` once; `credits` becomes NULL.
- [ ] Test a member with NULL credits: no money moves.
- [ ] Test insufficient pool: login continues, no partial write, credits stay unchanged, and the next login retries.
- [ ] Run the test member through a second login; no further money moves.
- [ ] Reconcile the bank ledger and balances.
