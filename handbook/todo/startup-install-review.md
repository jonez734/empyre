# startup and install review

Fixes the uncommitted `run-startup-as-module` refactor. The committed `run_install` (HEAD) is the
one the installs ran; restore it and reapply the fixes on top.

## Tests first

- [x] `run_install` has no undefined names (`connm`, `kwargs`, `libempyre`). The names were in the discarded uncommitted edits, never in HEAD; an AST check of `__main__.py` is clean
- [x] a failed startup module returns 1 from `run_install` (not 0)
- [x] `startup.main(args, **kwargs)` uses the passed `conn` and does not open its own session
- [x] `startup.verify` is gone; `startup/__init__.py` does not export `main` (so `startup.main` is the module)
- [x] no `{level.*}` markup in any `io.echo` in `__main__.py`, `main.py`, `startup/main.py`

## Code

- [x] restore `src/empyre/__main__.py` from HEAD, then reapply: `checkempyre` via `runmodule` with a real `conn`
- [x] merge `verify()` into `main(args, **kwargs)` in `startup/main.py` (read-only check, same return contract)
- [x] `main_exit_code` calls `startup.main(args, conn=conn)`
- [x] `src/empyre/main.py` game entry calls the same check on its own session
- [x] remove `{level.*}` markup from echoes; the `level=` argument styles each message
- [ ] (separate commit, not this concern) `src/empyre/town/ironworks/string_menu.py`: review the uncommitted edit, keep only what is intended

## Commits

- [x] `ccf2984` merge verify into startup main, use the caller's connection, remove level markup
- [x] `2dc3cda` tests pin the merged main and the generic ensure_shop_record
- [x] `412dc53` game entry runs the startup module
- [ ] NOT CLEAN: `fix-ironworks-prompt.md` was already staged and was included in `ccf2984`. It belongs in its own
      commit. Left as is: history is not rewritten without the user's OK. The change is one todo file.
- [ ] `string_menu.py` and the untracked add-market todo are not part of this concern; left for their own commits

## Verify

- [x] no new failure against the baseline. DB-backed tests: blocked. `zoid6test` has no `empyre` schema and `opencode` is not a superuser, so 168 tests stay red for environment reasons (captures/after-startup-fix.txt). No new failure against captures/baseline-failures-pre-startup-fix.txt
