# Quests: text files and file helpers do not match (not started)

Source: `src/empyre/quests/main.py` (`quest_run`) and `src/empyre/data/`.

## Today

- The quest table asks for these files, none of which exist under those names in `src/empyre/data/`:
  - `hauntedcave-intro.txt` (present as `quest-hauntedcave-intro.txt`)
  - `raidpiratecamp-intro.txt` (present as `quest-raidpiratecamp-intro.txt`)
  - `raidpiratecamp-fail.txt` (present as `quest-raidpiratecamp-fail.txt`)
  - `raidpiratecamp-win.txt` (present, name matches)
  - `zircon-fail.txt` (present as `quest-zircon-fail.txt`)
  - `zircon-win.txt` and `mountainsideship-win.txt` (absent; the present files are `quest-hauntedcave-win.txt` and `quest-mountainsideship-win.txt`)
  - `quest-zircon-intro.txt` matches.
- `quest_run` calls `util.buildfilepath` and `libempyre.QUESTDIR`. Neither exists: `bbsengine6.util` has no `buildfilepath` (only `filedisplay`), and `QUESTDIR` is not defined in `empyre/lib.py`. A quest with a `win` or `fail` text raises `AttributeError` before any file is read.
- The `intro` path uses `data.get(...)`, which raises `FileNotFoundError` for the wrong names.
- `util.diceroll` (used by the dead code in `isquestcompleted`) is not checked here.

## Plan

1. Owner decision: rename the files to the names the code asks for, or change the code to ask for the `quest-` names. Renaming is simpler if no other code uses the old names.
2. Decide where quest text lives and define `QUESTDIR` in one place. Use `filedisplay` with a real path helper, not `buildfilepath`.
3. Failing test per quest: its intro, win, and fail file resolves and exists.
4. Fix; full suite; commit; pointer bump.

## Open

- [ ] Owner decision: rename files or change code names.
- [ ] Owner decision: the location for quest text (`data/` package, or a path under the game tree).
