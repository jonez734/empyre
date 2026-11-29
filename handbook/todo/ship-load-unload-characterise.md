# Ship load and unload: characterise before any change (not started)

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
