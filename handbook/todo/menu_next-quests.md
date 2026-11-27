# Quests menu -> menu_next (not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/quests/main.py`.

## Today

- Keys built at run time from `runnablequests` (digits `1..n`), plus `?` and `Q`. Default `Q`. `Q` exits.

## Plan

- Exit is `X`, with `Q` as its alias.
- `?` is a help option, as in combat.
- Build the offered options from `runnablequests` on each pass, so the keys match what can run.
- Keep the digit-to-quest mapping explicit, so a reordered list cannot silently change which quest a digit starts.

## Steps

1. Transcripts for 0, 1, and several runnable quests before conversion.
2. Characterisation tests; failing tests for the dynamic option list.
3. Convert; compare transcripts; explain differences; full suite; commit; pointer bump.

## Open

- [ ] Decide the behaviour when no quest is runnable.
