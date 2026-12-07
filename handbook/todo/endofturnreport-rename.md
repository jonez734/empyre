# Rename: yearlyreport -> endofturnreport

Status: code done, tests green (29 passing). Docs done here. Commit pending.

The report shown at the end of each play is now called the end of turn report. The
archive calls it a census/status report. "Yearly report" was misleading: nothing in
the game runs on calendar years. A play ends with this report; the player's "turn" is
one play.

## What changed

- Module: `src/empyre/yearlyreport.py` -> `src/empyre/endofturnreport.py`
- Heading shown to the player: "yearly report" -> "end of turn report"
- Module lists in `src/empyre/lib.py` (`SUBCOMMANDS`, `DEFAULT_MODULES`)
- Tests: `test_quests_subcommand.py` and `test_instructions_subcommand.py` (module
  lists); `test_sysop_and_yearly_bank.py` -> `test_sysop_and_endofturn_bank.py`
- `empyre.spec` module list and description
- `www/handbook/README.md` TODO line

## What did not change, and why

- **Bank transaction types** `yearly_receivables` and `yearly_payables`, and their
  descriptions ("Yearly report receivables" / "Yearly report payables"), are kept.
  They are ledger history. Renaming them would split one report's history across two
  names in bank reports. New transaction types may use the `endofturn` name.
- **`captures/pyflakes-empyre.txt`** is a dated capture of old lint output and is not
  updated.
- **`dist/` and `.pyc`** are build output and regenerate on the next build.

## Remaining

- Commit the rename as one change (module, lists, tests, spec, README, this note).
