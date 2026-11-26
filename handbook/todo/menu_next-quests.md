# Quests menu -> menu_next (not started)

Source: `src/empyre/quests/main.py`, the `io.inputchar` loop in `main()`.

## Today

- Keys: built at run time. `options` is derived from `runnablequests` (digits `1..n`), then `?Q` is added.
  Default `Q`. `Q` quits, `?` shows help.
- The chosen key indexes `runnablequests[ord(ch) - ord("1")]`, so the menu depends on what is runnable.
- The option set changes with the player, so it must be rebuilt on every pass.

## Plan notes

- Build `MenuOption`s from `runnablequests` on each pass, so the offered keys match what can run.
- `?` is help, which key mode does not use as a key: keep it as the `help=` callable, not an option.
- `Q` is the exit, so the protected pair needs `protected=("Q",)` or an alias arrangement. Confirm first.
- Numbers map by position. Keep the mapping explicit when converting, so a reordered quest list
  cannot silently change which quest a digit starts.

## Steps

1. Transcripts for each runnable-quest count (0, 1, several) before conversion.
2. Characterisation pty tests; failing tests for the dynamic option list.
3. Convert, compare transcripts, full suite, commit.

## Open

- [ ] Confirm the exit key (`Q`) and how `?` is handled.
- [ ] Decide the behaviour when no quest is runnable.
