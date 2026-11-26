# Colony menu -> menu_next (not started)

Source: `src/empyre/colony/main.py`, the `io.inputchar` loop in `main()`.

## Today

- Keys: `C 1 2 3 4`, default `C`. `C` continues (and ends the loop). `1` grain, `2` serfs,
  `3` nobles, `4` navigators. Each action only echoes its name today.
- The prompt is hand-built with its own colour tokens: `[C] Continue [1] Grain [2] Serf [3] Noble [4] Navigator`.
- No exit other than `C`.

## Conflict to decide first

Key mode needs an exit option, and `X`/`Q` are the protected pair. Colony's exit is `C`, a normal option,
not a protected key. Either:
1. Make `C` the exit and pass `protected=("C",)`, if `read_menu` accepts a protected key other than `X`/`Q`
   (the spec says protected keys must resolve to the exit, so check this first); or
2. Add `Q` as an exit alias of `C`, which changes the prompt.

Confirm the rule against `read_menu` before choosing.

## Steps

1. Transcripts for `C`, `1`, `2`, `3`, `4`, and an unknown key, before conversion.
2. Characterisation pty tests; the colony screen needs a seeded player with colonies.
3. Failing tests, convert, compare transcripts, full suite, commit.

## Open

- [ ] Check whether `read_menu` allows a protected key other than `X`/`Q`.
- [ ] Decide between the two options above.
