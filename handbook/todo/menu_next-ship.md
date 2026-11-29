# Ship menu -> menu_next (done)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. `read_menu(mode="key")` enforces this: X and Q are always protected.

## Done

- The inline `M` body is `rename()`, and `L`/`U`/`S` dispatch through the menu's `run`. Both are locked by `test_ship_menu_characterise.py`.
- Options built by `ship_menu_options`: `L`, `U`, `M`, `S`, and `X` (exit, alias `Q`). The prompt lists the keys from the same options.

## Open

- [ ] Characterisation covers the key paths through the menu, not a real ship's manifest. The transcript step (seeded data) is not done.
- [ ] Seed a ship for the pty test, or stub it as the main-menu test does.

Source: `src/empyre/ship/main.py`.

## Today

- Keys `U L M S X Q`, default `X`. `X` is "Exit to dock" and `Q` also exits. Both already follow the rule.
- `M` opens a name prompt and saves the ship; `L`, `U`, and `S` have inline bodies in the same loop.

## Plan

- No conflict: the default `X` exit works with no override, and `Q` is an alias.
- Lift the inline bodies into named functions (own commit, own tests) before converting the dispatch.

## Steps

1. Transcripts for each key on a ship with a known manifest (needs seeded data).
2. Lift the inline bodies into functions; tests; commit.
3. Convert the dispatch to `read_menu(mode="key")`; compare transcripts; full suite; commit; pointer bump.

## Open

- [ ] Seed a ship for the pty test, or stub it as the main-menu test does.
