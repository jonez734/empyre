# empyre instructions as a subcommand (done)

Source: `src/empyre/lib.py` (`SUBCOMMANDS`, around line 609), `src/empyre/instructions.py`.

## Today

- Done: `instructions` is in `SUBCOMMANDS` (`src/empyre/lib.py`). `empyre instructions` runs the module, signed in.
- `DEFAULT_MODULES` is unchanged, and the main menu's `I` row (`src/empyre/main.py:27`) is unchanged.
- Tests: `src/tests/test_instructions_subcommand.py` (9 tests). Full suite: 1023 passed, 11 failed (pre-existing).

## Decisions (owner)

- Subcommand behaviour is the same as the other subcommands: sign in and load a player first.
- The main menu's `I` row is unchanged.

## Plan (completed)

1. [x] Failing tests in `src/tests/test_instructions_subcommand.py`: the subcommand is registered, it is not a default
   module, `parse_args` sets `_subparser`, `run_game` runs `"instructions"`, and `main` returns True with a player.
2. [x] Added `"instructions"` to `SUBCOMMANDS`. `DEFAULT_MODULES` unchanged.
3. [x] Ran the new tests, the dispatch, signature, and quests tests, then the full suite.
4. [ ] Review and commit.

## Open

- [ ] Depends on `instructions-echo-file.md` for the text display; the subcommand itself does not.
