# Ship manifest persistence: two save paths, trace which one runs (done)

Sources: `src/empyre/ship/manifest.py` (`load`, `save`) and `src/empyre/ship/lib.py` (`Ship.save`).

## Today

- `manifest.save(ship)` runs `update empyre.ship set manifest=...` on the `empyre.ship` table.
- `Ship.save()` writes `manifest` through `database.update(... "empyre.__ship" ...)`, which is the table `load` reads from (`select * from empyre.ship`). `empyre.ship` and `empyre.__ship` are different objects, one likely a view.
- Load and unload call `ship.save()`, not `manifest.save`. So `manifest.save` may be unused, or may write to a different object than `Ship.save`.

## Plan

1. Confirm with the schema: is `empyre.ship` a view over `empyre.__ship`? Check the SQL in `src/empyre/sql/`.
2. Find every caller of `manifest.save` and `manifest.load`. If none are live, delete them with a test that the module has no unused save path.
3. If `empyre.ship` is a view, make sure `update` through it persists (or write to `__ship` directly as `Ship.save` does).
4. Characterisation test: load then unload then `ship.save()` leaves the stored manifest equal to the in-memory one.

## Open

- [ ] Confirm the schema relationship before changing anything.

## Done

- Confirmed the schema: `empyre.ship` is a non-updatable view (`is_updatable = NO`) joined over the base table `empyre.__ship`. Writes through it cannot persist.
- No live callers of `manifest.save` or `manifest.load`. Both were removed, with their `sql`, `database`, and `_table_identifier` imports. `load.py`'s unused `manifest` import was removed.
- The live helpers `select_item` and `get_entry` are kept (used by unload).
- Tests: `src/tests/test_ship_manifest_persistence.py`.
