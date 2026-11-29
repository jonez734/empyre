# Ship edit loop: convert _edit to read_menu key mode (done)

Source: `src/empyre/ship/lib.py`, `_edit()`.

## Today

- Reads with `io.inputchar(..., "MNOAKQ", "")`. Keys: `N` name, `O` owner, `A` navigator, `K` kind, `L` load, `U` unload, `Q` quit. Empty default.
- The prompt is a literal string, not built from the options.
- Reached from the build path (`build()`) and from `selectship`'s edit key.

## Plan

1. Characterisation tests first: each key, `Q`, and an unknown key, driven through the current loop.
2. Failing test: the options are `MenuOption`s; `Q` is the exit with `X` as the protected key; the prompt comes from the options.
3. Convert with `read_menu(mode="key")`. `X` is the exit, `Q` its alias. Keep the `N`, `A`, `K`, `L`, `U` bodies unchanged.
4. Note: `O` (owner) is listed in the prompt but has no branch today. Decide with the owner whether it is an option or removed (see the related owner question below).
5. Full suite; commit; pointer bump.

## Open

- [ ] Owner decision: `O` owner has no action. Implement, or remove from the prompt.

## Done

- `_edit` reads through `read_menu(mode="key")`. Options come from `ship_edit_options`: `N` (name), `A` (navigator), `K` (kind), and `X` (exit, alias `Q`). The prompt lists those keys.
- `L` and `U` were removed from the loop: the old prompt string (`MNOAKQ`) never accepted them, so their branches could not be reached. The ship menu owns load and unload.
- `M` and `O` were removed from the prompt: neither had an action. `O` (owner) stays open for the owner (see below).
- Characterisation: `src/tests/test_ship_edit_characterise.py` pins Q, unknown keys, A with and without coins, K, and O. Option shape: `test_ship_edit_options.py`.

## Open

- [ ] Owner decision: whether owner (`O`) should be editable. It is not offered in the loop now.
