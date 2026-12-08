# Showing history to the player

Status: built in `3ef8d68`. Live check pending. Depends on: history-table (done), island-census (done).

Players need a way to see the history the end of turn report records: per island, per turn,
with the totals. A sysop can look at any player's history by moniker.

## Entry point

- [x] Subcommand `history` (`3ef8d68`), not a default module.

## Entry point detail

A new menu option in the end of turn area, or a subcommand next to `endofturnreport`
(`lib.py` SUBCOMMANDS). Name: `history`. It is not part of the default play run; it is
reached on demand, so a play still ends with the end of turn report.

## What is shown

- Subject: the current player's islands (`empyre.__island` where `playermoniker` is the
  player), one section per island.
- For each island, one row per turn (`empyre.history_turn`), newest first, with columns
  births, natural deaths, captured, colony.
- A total row across the islands for each turn.
- A page size and a "more" prompt, so long histories paginate.

## Sysop: pick a moniker

- A sysop sees the same history for any player.
- The sysop is asked for a moniker first (`io.inputstring`, default: the sysop's own
  moniker). The moniker is validated against `empyre.__player` before any history is read;
  an unknown moniker prints "no such player" and returns.
- A non-sysop never gets the prompt and always sees their own history. The moniker prompt
  must not accept a moniker from a non-sysop, even by typing it.
- The access check is `member.checkflag(args, "SYSOP")`, the same check the maint menu uses.

## Data

- Read only. Use `empyre.history_turn` for the pivot and `empyre.history` for detail.
- Reads go through the player's own role or the sysop role; no writes.

## Tests

- [x] A non-sysop sees only their own islands and is never prompted for a moniker.
- [x] A sysop is prompted, and the moniker they enter is the one read.
- [x] An unknown moniker prints "no such player" and reads nothing.
- [x] Totals equal the sum of the island rows for each turn.
- [x] A player with no islands sees an empty history, not an error.
- [x] Pagination: a history longer than one page shows the first page and a more prompt.
