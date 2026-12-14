# empyre install: step modules and run_install rewrite

Decisions (from the planning discussion):

- Step modules come before the scan conversions. The install is the blocker.
- Install writes opt in to `raise_on_error=True`. The bbsengine6 default stays `False`, so murdermotel's branching callers are unchanged.
- Live `zoid6` steps are run by jam or zoid6. See `install-steps-live-checklist.md`.

## Already in place (bbsengine6, committed)

- [x] `connect()` honours a passed `conn` (64da38a)
- [x] `Account.get_or_create`, `Account.ensure` (c59e766); `ensure_shop` checks the account on its conn (dcbe7a4)
- [x] funding path takes `conn`: `get_balance`, `allocate`, `install_app_account` (e4e7d00)
- [x] `insert(on_conflict="nothing", conflict=...)`, `update(where=..., where_not=...)`, `raise_on_error` (84d5c10)
- [x] casino table accounts via `Account.ensure(..., currency="tokens")` (a609a1c)

## 1. Helpers (`src/empyre/install/helpers.py`; moved from `startup/helpers.py` in 4d5bde4)

Tests first.

- [x] `ensure_town_shop(args, moniker, location, bankaccount, modulepath, **kwargs)`: `Account.ensure` (coins), then `ensure_shop`, then the `empyre.__shop` town row. Uses the passed `conn` only (affda1f, 4d5bde4).
- [x] a rerun changes nothing; the account row precedes the shop row; the commit is left to the caller (test_install_helpers)
- [x] `ensure_items`: now bbsengine6's generic writer, `bbsengine6.shop.items.ensure_items(args, conn, shop, items)` (5dd065b). empyre re-exports it. Uses `insert(on_conflict="nothing")`.
- [x] `ensure_town_shop` writes both rows for `ironworks` and `market`, with `barbarians_bank` for market (install/ironworks.py, install/market.py)

## 2. Step modules (`src/empyre/install/`)

Each module has `init`, `access`, `buildargs`, and `main(args, **kwargs) -> bool`. `main` reads `conn` from kwargs and returns `False` on failure with no partial write.

- [x] `install/__init__.py`
- [ ] `install/precheck.py`: zoid6 pool present (refuses if `zoid6 --install` has not run)
- [ ] `install/fund_app.py`: `empyre_bank` via `Account.ensure`, funded through `install_app_account(conn=...)`
- [ ] `install/counterparties.py`: `barbarians_bank`, `ironworks_bank` via `Account.ensure`
- [ ] `install/currency.py`: `set_empyre_currency` on the passed conn
- [x] `install/ironworks.py` (renamed from `iron_works`; 659340c): `ensure_town_shop("ironworks", ...)` and Iron Works items
- [x] `install/market.py`: `ensure_town_shop("market", ..., "barbarians_bank", ...)` and market items
- [ ] `install/sawmill.py`: `create_sawmill` on the passed conn
- [ ] `install/shop_float.py`: float per shop, one run per shop
- [x] `install/objects.py` (runmodule name `objects`, renamed from `install.startup`; 4d5bde4): the install's schema objects, moved from `startup/main.py` (e319798); creates no shop rows

Each module gets tests for: uses the passed `conn` only (no second session), creates its rows once, a rerun changes nothing, returns `False` with no partial write.

## 3. run_install rewrite (`src/empyre/__main__.py`)

- [x] restore `__main__.py` from HEAD (discards the broken working-tree diff)
- [x] one `libempyre.runmodule(args, "install.<step>", conn=conn)` per step, in order, on one session (aef92d6)
- [x] stop at the first `False`, return 1; no direct imports of install, startup, bank, or shop modules
- [x] remove `_shared`: no reference left in empyre; `create_sawmill` and `create_shop_float` take `database.connect(conn=...)`
- [x] check `runmodule` returns `main`'s value (confirmed by probe)

## 4. Registration

- [x] empyre registers each step with bbsengine6's `register_steps` (generic, in bbsengine6 module.py; 5bdfc7a)
- [x] a test that an unregistered module name is refused by `runmodule` (test_install_registration)
- [x] module names come from the fixed `STEPS` tuple in code, never from input

## Verification

- [x] empyre suite against `captures/baseline-ids.txt`: no new failures from the install work, except 6 market fixtures blocked on the live datecreated migration (see Known blocked)
- [x] bbsengine6 suite (8 known pre-existing failures) and shop suite pass

## Known blocked

- The market DB fixtures (test_market_seed x5, test_market_restock x1) fail on the test database: `shop.__shop` there has no `datecreated`. Run `migrate_shop_datecreated.sql` against zoid6test (or the live checklist step 1) and they pass.
- [ ] bbsengine6 suite and shop suite (126) unchanged
- [ ] the live install is verified by the checklist, not here (`opencode` is not a superuser on zoid6test)

## Commits

One concern each, explicit paths, nothing pushed:
helpers; each step module with its tests; `install/objects.py` (was `startup/install.py`); `run_install` rewrite; `_shared` removal; registration.
