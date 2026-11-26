# Maintenance menu -> menu_next (not started)

Source: `src/empyre/maint/main.py`, the `io.inputchar` loop in `main()`.

## Today

- Keys offered: `X E L R S Y Q`. Default empty. `Q` quits; `X` is also a key in the set.
- Help: `mainthelp()`, which prints the key list.
- Also reads `player` and `sysop` (`member.checkflag`) before the loop.

## Conflict to decide first

Key mode protects `X` as the exit and makes `Q` its alias. Maintenance uses `X` as an ordinary key
and `Q` as the exit. Either:
1. Pass `protected=("Q",)` and keep `X` as a normal option, as the town menu plans to do; or
2. Move the `X` option to another letter.

Option 1 matches the town decision, so it is the likely answer. Confirm before converting.

## Steps (same method as the main menu, `d5f76f9`)

1. Record "before" transcripts for every key with `captures/record_keys.py` (empyre `captures/`, git-ignored).
2. Characterisation pty tests for the seven-plus keys, passing on the current code.
3. Failing tests for the `MenuOption` shape and `protected=`.
4. Convert; the rows come from the same table as the options.
5. Compare the "after" transcripts byte for byte; explain any difference.
6. Full suite; commit.

## Open

- [ ] Decide the `X`/`Q` exit conflict (above).
- [ ] Check `D` and the other branches still dispatch after conversion.
