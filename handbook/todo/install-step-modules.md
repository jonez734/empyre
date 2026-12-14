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

## 1. Helpers (`src/empyre/startup/helpers.py`)

Tests first.

- [ ] `ensure_town_shop(args, moniker, location, bankaccount, modulepath, **kwargs)`: `Account.ensure` (coins), then `ensure_shop`, then the `empyre.__shop` town row. Uses the passed `conn` only.
- [ ] a rerun changes nothing; the account row precedes the shop row; the commit is left to the caller
- [ ] `ensure_items(conn, shop, items)`: one writer for Iron Works and market items and stock, using `insert(on_conflict="nothing", conflict=["moniker"])`
- [ ] `ensure_town_shop` writes both rows for `ironworks` and `market`, with `barbarians_bank` for market

## 2. Step modules (`src/empyre/install/`)

Each module has `init`, `access`, `buildargs`, and `main(args, **kwargs) -> bool`. `main` reads `conn` from kwargs and returns `False` on failure with no partial write.

- [x] `install/__init__.py`
- [ ] `install/precheck.py`: zoid6 pool present (refuses if `zoid6 --install` has not run)
- [ ] `install/fund_app.py`: `empyre_bank` via `Account.ensure`, funded through `install_app_account(conn=...)`
- [ ] `install/counterparties.py`: `barbarians_bank`, `ironworks_bank` via `Account.ensure`
- [ ] `install/currency.py`: `set_empyre_currency` on the passed conn
- [ ] `install/iron_works.py`: `ensure_town_shop("ironworks", ...)` and Iron Works items
- [ ] `install/market.py`: `ensure_town_shop("market", ..., "barbarians_bank", ...)` and market items
- [ ] `install/sawmill.py`: `create_sawmill` on the passed conn
- [ ] `install/shop_float.py`: float per shop, one run per shop
- [x] `install/startup.py` (runmodule name `install.startup`): the install's schema objects, moved from `startup/main.py` (e319798); creates no shop rows

Each module gets tests for: uses the passed `conn` only (no second session), creates its rows once, a rerun changes nothing, returns `False` with no partial write.

## 3. run_install rewrite (`src/empyre/__main__.py`)

- [ ] restore `__main__.py` from HEAD (discards the broken working-tree diff)
- [ ] one `libempyre.runmodule(args, "<module>", conn=conn)` per step, in order, on one session
- [ ] stop at the first `False`, return 1; no direct imports of install, startup, bank, or shop modules
- [ ] remove `_shared` from `bank_install.py` once no step uses it
- [ ] check `runmodule` returns `main`'s value (already confirmed by probe)

## 4. Registration

- [ ] empyre registers each module it runs with bbsengine6's module registry
- [ ] a test that an unregistered module name is refused by `runmodule`
- [ ] module names come from a fixed list in code, never from input

## Verification

- [ ] empyre suite against `captures/baseline-failures-pre-startup-fix.txt`: no new failures (168 DB-environment failures are the known baseline)
- [ ] bbsengine6 suite and shop suite (126) unchanged
- [ ] the live install is verified by the checklist, not here (`opencode` is not a superuser on zoid6test)

## Commits

One concern each, explicit paths, nothing pushed:
helpers; each step module with its tests; `startup/install.py`; `run_install` rewrite; `_shared` removal; registration.
