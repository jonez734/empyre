# Combat menu -> menu_next (converted, e8e90fe)

Source: `src/empyre/combat/main.py`, the `io.inputchar` loop in `main()`. Menu rows are in `MENU`.

## Today

- Keys: `1 2 3 4 5 6 ? Q`. `1`-`5` run the attack modules from `MENU`; `6` and `Q` both cease fighting;
  `?` shows help (`combathelp`). Default `Q`.
- Any other key prints `Not Yet Implemented`. That branch is kept (decided).
- The menu is entered only after an opponent is chosen and a self-attack is confirmed.
- `io.inputchar` is an alias of `io.inputchoice`, so the reader is call-compatible with key mode.

## Plan notes

- `6` is an alias of `Q`. `?` is help, passed as `help=`, not an option.
- Keep the "Not Yet Implemented" branch for keys the menu accepts but does not handle.
- Each attack option's action runs `lib.runmodule(args, callback, otherplayer=..., **kwargs)`, and the
  message `attack failed (module error)` on a False return is kept.
- Exit is `Q`, so `protected=("Q",)` is needed here as well; confirm against the town decision.

## Steps

1. Transcripts for `1`-`6`, `?`, `Q`, and an unknown key, before conversion. Needs a seeded opponent.
2. Characterisation pty tests (the opponent selection needs a stub).
3. Failing tests for the option shape and `protected=("Q",)`.
4. Convert; compare transcripts; full suite; commit.

## Done

- Converted in `e8e90fe`. Transcripts for every key are byte-identical before and after.
- `?` is a `MenuOption` whose action echoes `Help` and reprints the menu, since key mode does not treat `?`
  as help.
- The `Not Yet Implemented` branch is no longer reachable: key mode rings the bell on an unmatched key.

## Open

- [ ] Decide whether to keep the "Not Yet Implemented" message at all. You chose to keep it; it is now dead code.
