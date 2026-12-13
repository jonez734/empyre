# empyre shop: town row references the shared record

Settled decisions:

- `shop.__shop` (bbsengine6) is the only home for `status`, `modulepath`, `dateupdated`, `ownermoniker`.
- `empyre.__shop` is the Iron Works and market town row: moniker (FK to shop.__shop), location, datecreated.
- empyre references shop, never the reverse.

## Files

- `src/empyre/sql/__shop.sql`: fresh-install shape (moniker FK, location, datecreated).
- `src/empyre/sql/shop.sql`: `empyre.shop` view, rebuilt from shop.__shop and empyre.__shop. Fixes the stale
  `s.owner` column that made the old view fail on a fresh install.
- `src/empyre/sql/migrate_shop_town_references_shop.sql`: the live migration. Refuses on orphans before changing
  anything; adds the FK; drops status, modulepath, dateupdated; rebuilds the view. Idempotent.

## Tests

- [ ] `__shop.sql` declares the FK to shop.__shop and no status, modulepath, dateupdated (static check)
- [ ] `shop.sql` selects no `s.owner` column (static check)
- [ ] the migration refuses on an orphan before any change (live DB; not run here)

## Live database (run by jam or zoid6, NOT opencode)

- [ ] back up the `empyre` and `shop` schemas first
- [ ] confirm `ironworks` and `market` exist in `shop.__shop` (the migration refuses otherwise)
- [ ] run `src/empyre/sql/migrate_shop_town_references_shop.sql`
- [ ] confirm `select * from empyre.shop` returns the ironworks and market rows
- [ ] confirm `\d empyre.__shop` shows the FK and only moniker, location, datecreated

## Not verified here

- The migration and view have not run against a database. zoid6test has no empyre schema and opencode cannot create a
  database, so there is nothing to run them on. The SQL has not been syntax-checked by a parser.
