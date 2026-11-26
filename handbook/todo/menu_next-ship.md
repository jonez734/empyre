# Ship menu -> menu_next (not started)

Source: `src/empyre/ship/main.py`, the `io.inputchar` loop around the ship submenu.

## Today

- Keys: `U L M S X Q`, default `X`. `X` and `Q` both exit ("Exit to dock").
- The screen lists `[L] Load`, `[U] Unload`, `[M] Moniker`, `[S] Sail`, `[X] Exit to dock`.
- `M` is not a pure dispatch: it opens `libship.inputshipname(...)` and then saves the ship. Load and
  unload and sail have their own bodies in the same loop.

## Conflicts to decide first

1. `X` is the default and "Exit to dock", so it is the exit. `Q` is also an exit. That matches key
   mode's `X` exit with `Q` alias, so no `protected=` override is needed. Confirm.
2. The action bodies are inline, not modules. Each needs to become a closure, which is more work than
   the menu conversions above. Decide whether to lift them into functions first.

## Steps

1. Transcripts for each key on a ship with a known manifest, before conversion.
2. Characterisation pty tests; the ship and manifest need seeded data.
3. Lift the inline bodies into named functions (a separate commit), with their own tests.
4. Convert the dispatch to `read_menu`, compare transcripts, full suite, commit.

## Open

- [ ] Decide whether the inline bodies are lifted first (recommended).
- [ ] Seed a ship for the pty test, or stub it as the main-menu test does.
