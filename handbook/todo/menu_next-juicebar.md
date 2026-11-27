# Juice bar menu -> menu_next (not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/town/juicebar.py`.

## Today

- Keys `H`, plus `Z` for sysop, and `X`/`Q` to exit. Default `X`. The prompt reads `juicebar [HX]`.

## Plan

- Already follows the rule. Convert with `X` as exit and `Q` as alias.
- Build the prompt's key list from the same options, so `[HX]` cannot drift from the keys offered (`Z` only for sysop).

## Steps

1. Transcripts for `H`, `X`, `Q`, and an unknown key, as a player and as a sysop, before conversion.
2. Characterisation tests; convert; compare; full suite; commit; pointer bump.
