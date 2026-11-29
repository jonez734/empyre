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

- [ ] Stub `selectresource` and `select_item` return shapes (`op.status`, `op.item.pk`) from the real listbox.

## Done

- `src/tests/test_ship_load_unload_characterise.py`: 9 characterisation tests pass (load within stock, adds to an existing entry, over stock refused, zero/negative refused, aborted, cancelled selection; unload within manifest, over manifest refused, zero aborts).
- One strict xfail: unloading a resource not on the manifest raises `TypeError` (unload.py reads `manifestentry["value"]` before the not-on-board check). Recorded for item 7.
