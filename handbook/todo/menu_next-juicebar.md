# Juice bar menu -> menu_next (done)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. `read_menu(mode="key")` enforces this: X and Q are always protected.

## Done

- Options built by `juicebar_menu_options(run, quit_action, sysop)`. `Z` is offered only to a sysop. The prompt lists the keys from the same options, so `[(X)H]` for a player and `[(X)HZ]` for a sysop.
- `H` and `Z` bodies are unchanged placeholders (`hire mercs`, and `maint` followed by `z(args)`).

## Open

- [ ] `H` (hire mercs) is a placeholder that only echoes. Real hiring is not implemented.

Source: `src/empyre/town/juicebar.py`.

## Today

- Keys `H`, plus `Z` for sysop, and `X`/`Q` to exit. Default `X`. The prompt reads `juicebar [HX]`.

## Plan

- Already follows the rule. Convert with `X` as exit and `Q` as alias.
- Build the prompt's key list from the same options, so `[HX]` cannot drift from the keys offered (`Z` only for sysop).

## Steps

1. Transcripts for `H`, `X`, `Q`, and an unknown key, as a player and as a sysop, before conversion.
2. Characterisation tests; convert; compare; full suite; commit; pointer bump.
