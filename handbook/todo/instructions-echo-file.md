# Instructions and quests use io.echo_file with engine defaults (planned)

Sources: `src/empyre/instructions.py:20`, `src/empyre/quests/main.py:77` and `:88`.

## Today

- `instructions.py` calls `util.filedisplay(data.get("instructions.txt"))`. `data.get()` returns a file object.
- `quests/main.py` calls `io.echo_file(str(path), page_size=QUEST_PAGE_SIZE, wordwrap=True)`, with
  `QUEST_PAGE_SIZE = 20`. Both values are the engine defaults.
- `src/empyre/data/instructions.txt` is a real file in the package.

## Decisions (owner)

- Both use the engine's default `echo_file` settings. No explicit `page_size` or `wordwrap`.
- Remove `QUEST_PAGE_SIZE`.

## Plan

1. Failing tests:
   - New `src/tests/test_instructions_echo_file.py`: `main()` calls `io.echo_file` (not `filedisplay`) with a real path
     from `importlib.resources.as_file`, passes no `page_size` or `wordwrap`, and returns True.
   - `src/tests/test_quest_display_echo_file.py`: the quest call passes no `page_size` or `wordwrap`.
2. `instructions.py`: `with resources.as_file(resources.files("empyre.data") / "instructions.txt") as path:
   io.echo_file(str(path))`. Remove the commented-out line.
3. `quests/main.py`: `io.echo_file(str(path))`. Remove `QUEST_PAGE_SIZE`.
4. Run the tests, then the full empyre suite against baseline (1004 passed, 11 failed, 8 errors).
5. Review before commit.

## Open

- [ ] Depends on `echo-file-file-objects.md` only if the path form is replaced later. The path form works now.
