# Ship edit: rename prompt shows the old name as its label (done)

Source: `src/empyre/ship/lib.py`, `_edit()`, the `N` branch.

## Today

- `inputshipname(args, ship.moniker, completer=..., verify=..., **kwargs)` passes the current name as `prompt`. Its signature is `inputshipname(args, prompt, currentmoniker="", ...)`, so the default value is empty.
- Result: the rename prompt displays the old name as its label, and the input field starts blank.

## Plan

1. Failing test: calling the `N` branch with a ship named `Argo` shows a prompt containing `ship's moniker:` and passes `Argo` as `currentmoniker`.
2. Change the call to `inputshipname(args, "ship's moniker:", ship.moniker, ...)`, matching `ship/main.py` `rename()`.
3. Full suite; commit; pointer bump.

## Done

- Fixed in `_edit` `N` branch: prompt is `ship's moniker:`, current name is `currentmoniker`. Test:
  `src/tests/test_ship_edit_rename_prompt.py`.
- `inputshipname` validates against the `inputstring` buffer-first verifier contract, and `Ship.save(moniker=...)` keeps the
  loaded Ship object synchronized after the primary-key update. See `ship-name-completer.md` for the verifier adapter.
