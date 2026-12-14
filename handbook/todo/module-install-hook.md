# Install hook for module packages (deferred)

> Superseded: `create_iron_works` and `create_market` no longer run from `__main__`. Each shop is an install step (`install.ironworks`, `install.market`), registered through bbsengine6 `register_steps`.

Status: deferred, low priority. Decided with the user: keep the simpler direct install call for now.

Current state:
- `src/empyre/__main__.py` seeds each shop by calling its module directly: `bank_install.create_iron_works(...)` and
  `market_seed.create_market(...)`. Each call is written out in the install sequence.
- The contract (`init`, `access`, `buildargs`, `main`) does not include an install step, so the install cannot ask a module to seed
  itself.

Idea (not built):
- A package exposes an optional `install(args, conn, config)` function. The install loops over the installed modules that have
  one and calls it, in a fixed order.

Todo:
- [ ] Decide whether the install hook is worth the extra contract surface, once there are three or more packages that seed
  (currently Iron Works and market).
- [ ] If yes: add `install` to the optional contract in `bbsengine6.module`, with a signature stub and a check.
- [ ] Add a registry list in `__main__.py` for the install order, and a test that the order is fixed.
- [ ] Move `create_iron_works` and `create_market` behind the hook, and test a rerun is still a no-op.
- [ ] Full empyre and bbsengine6 suites before the commit.
