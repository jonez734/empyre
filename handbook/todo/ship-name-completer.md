# Ship name tab completion: completeShipName has the wrong shape (not started)

Source: `src/empyre/ship/lib.py`, class `completeShipName`.

## Today

- Readline-style: `complete(text, state)`. `bbsengine6.io.inputstring` calls `completer(word, curpos=..., **kwargs)` and expects a list. So ship-name completion never runs.
- Same fault as the player completer fixed in commit (empyre f03e66a).

## Plan

1. Failing test: `completeShipName` is callable as `completer(word, curpos=0)` and returns the ship names for that player that start with `word`.
2. Replace the class with `bbsengine6.io.completemoniker` over `empyre.__ship` (`moniker` column, filtered to `playermoniker`). If the filter is needed, extend `completemoniker` with an optional where clause, with its own test first.
3. Remove `completeShipName`; update `_edit` to pass the new completer.
4. Full suite; commit; pointer bump.
