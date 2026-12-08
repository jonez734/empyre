# Turn history: the 99 cap and sysop turns

Status: decided, no code. Applies to: history-table, census-applied-to-serfs.

## Decisions

- [x] **Report every play.** The history key is the play timestamp (`datelastplayed`),
  so the report has no cap. Turns granted by a sysop (`sysopoptions.py:47`) or by the
  Zircon quest (`quests/zircon/main.py:80`) are reported like any other play.
- [x] **`TURNSPERDAY` limits play, not the report.** `player.py:17` (99) and the stop in
  `play.py:60` are unchanged.
- [x] **Keying on `turncount` is rejected.** `turncount` is a lifetime count that a sysop
  can lower, and the Zircon quest subtracts from it. A decrease would reuse turn
  numbers and silently overwrite history rows.

## Facts checked in the code

- `turncount` is never reset automatically. It only goes up (`play.py:70`), is capped
  at `TURNSPERDAY` by `play.py:60-62`, and can be set by hand (`sysopoptions.py:47`).
- Earlier notes said it resets daily. That was wrong.

## Tests (write first)

- A play with `turncount` at or above `TURNSPERDAY` still writes its history rows.
- A sysop-lowered `turncount` does not overwrite earlier history (different timestamp).
