# Ship name completion and rename validation (done)

Source: `src/empyre/ship/lib.py`, class `completeShipName`.

## Historical completion issue

- The old `completeShipName` used readline-style `complete(text, state)`. `bbsengine6.io.inputstring` calls
  `completer(word, curpos=..., **kwargs)` and expects a list, so ship-name completion never ran.
- Same fault as the player completer fixed in commit (empyre f03e66a).

## Plan

1. Failing test: `completeShipName` is callable as `completer(word, curpos=0)` and returns the ship names for that player that start with `word`.
2. Replace the class with `bbsengine6.io.completemoniker` over `empyre.__ship` (`moniker` column, filtered to `playermoniker`). If the filter is needed, extend `completemoniker` with an optional where clause, with its own test first.
3. Remove `completeShipName`; update `_edit` to pass the new completer.
4. Full suite; commit; pointer bump.

## Done

- `completeShipName` removed. `shipnamecompleter(args, conn, player)` returns `completemoniker` over `empyre.ship.moniker`, filtered to the player's `playermoniker` (uses the optional `where` added in bbsengine6 9b7d7c5).
- `_edit` opens a lookup connection for the length of the `N` prompt, as the console does. Test: `src/tests/test_ship_name_completer.py`.
- `inputshipname` passes `_prompt_verify_ship_name_not_found` to `inputstring`; the adapter translates the buffer-first
  `verify(buffer, args=..., pool=...)` callback into `verifyShipNameNotFound(args, moniker, ...)`. Passing the latter
  directly caused a `multiple values for args` exception, which `inputstring` treated as a rejected name.
- The unchanged current name is accepted case-insensitively so the UI can report “no change”; other existing names remain
  rejected.
- A successful `Ship.save(moniker=...)` updates both the database primary key and the loaded object's `moniker`; a failed
  database update leaves the in-memory name unchanged. Tests: `test_ship_name_completer.py`, `test_ship_api_mocked.py`,
  `test_ship_lifecycle.py`, and `test_ship_menu_characterise.py`.
