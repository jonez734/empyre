# Ship name tab completion: completeShipName has the wrong shape (done)

Source: `src/empyre/ship/lib.py`, class `completeShipName`.

## Today

- Readline-style: `complete(text, state)`. `bbsengine6.io.inputstring` calls `completer(word, curpos=..., **kwargs)` and expects a list. So ship-name completion never runs.
- Same fault as the player completer fixed in commit (empyre f03e66a).

## Plan

1. Failing test: `completeShipName` is callable as `completer(word, curpos=0)` and returns the ship names for that player that start with `word`.
2. Replace the class with `bbsengine6.io.completemoniker` over `empyre.__ship` (`moniker` column, filtered to `playermoniker`). If the filter is needed, extend `completemoniker` with an optional where clause, with its own test first.
3. Remove `completeShipName`; update `_edit` to pass the new completer.
4. Full suite; commit; pointer bump.

## Done

- `completeShipName` removed. `shipnamecompleter(args, conn, player)` returns `completemoniker` over `empyre.ship.moniker`, filtered to the player's `playermoniker` (uses the optional `where` added in bbsengine6 9b7d7c5).
- `_edit` opens a lookup connection for the length of the `N` prompt, as the console does. Test: `src/tests/test_ship_name_completer.py`.
