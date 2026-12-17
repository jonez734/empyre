# Ship load and unload: characterise before any change (done)

Sources: `src/empyre/ship/load.py` (`main`), `src/empyre/ship/unload.py` (`main`).

## Today

- No test drives either `main`. The manifest shape is `{resource: {"value": n}}`: load writes it, unload reads `["value"]`.
- Both call `libempyre.selectresource` or `manifest.select_item`, then `io.inputinteger`, then `player.save()`, `ship.save()`, and `database.commit(args)`.

## Plan

1. Characterisation tests with the resource listbox, `inputinteger`, and the save calls stubbed:
   - load: an amount within the player's stock moves it onto the manifest; over the stock is refused; zero or negative is refused; `None` aborts.
   - unload: an amount within the manifest moves it to the player; over the manifest is refused; zero aborts.
2. Record the observed messages and resulting values. These pin behaviour for items 6 and 7.
3. No code change in this item.

## Open

- [ ] Pin `select_item` return shape (`op.status`, `op.item.pk`) from the real manifest listbox.

## Done

- `src/tests/test_ship_load_unload_characterise.py`: 10 characterisation tests pass (load within stock, adds to an existing entry, over stock refused, zero/negative refused, aborted, cancelled selection; unload within manifest, over manifest refused, zero aborts, absent resource).
- `selectresource` now constructs the shared Listbox with its actual `items` argument and forwards `player`/`ship` context.
  Load requests `kind="ship"`, filters non-shippable resources, and disables entries with no player stock; the generic player
  editor retains all resources, including zero-valued ones. Rows use the shared Listbox renderer for width, disabled, and
  highlight styling. Coverage: `src/tests/test_selectresource.py` exercises normal and highlighted rows.
- In Ship mode, `F` toggles between shippable-only and all-resource views; non-shippable entries remain disabled. A temporary
  bottom-bar object fragment shows the active filter state and is unregistered when the selector closes.
- Disabled resource rows remain visible in gray. `KEY_DOWN` skips them while advancing the paint cursor across their rows,
  so a following enabled resource does not overwrite the disabled row.
- `ship.main` passes its caller-owned `conn` to load/unload; player, ship, and island stock writes use that connection, and
  the operation commits it once. The submodules never call `database.commit()` without `conn`.
- The absent-resource case was a strict xfail, fixed in the unload clamp item and now a passing test.
