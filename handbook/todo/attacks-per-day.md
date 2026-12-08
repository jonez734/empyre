# Attacks per day throttle

Status: in progress. Raised by the user: throttle attacks per day, island or otherwise, because
bots can attack repeatedly.

## Design

- [x] Pure rules: day rollover, count, limit (`combat/attacks_per_day.py`, tests `test_attacks_per_day.py`).
- [x] Schema: two columns on `empyre.__player`, migration, `player.sql` (`9aba5b7`). Applied to zoid6test.
- [x] Saved with the player: registered in `ATTRIBUTES` (`e6ac650`).
- [x] Gate in the combat menu's `run`, before any attack module (`4155298`).
- [x] Count for island attacks: via the menu gate, which counts every attack that runs. The island commit does not count separately, so there is no double count.
- [x] Count for the other attack kinds: via the same menu gate.
- [x] Apply the migration to `zoid6` (`migrate_attacks_per_day.sql`, applied; the columns are live).

Design detail:

- [x] **Count.** Two columns on `empyre.__player`: `attacksday` (the calendar date the count
  belongs to) and `attackstoday` (attacks made on that date). A new calendar day restarts the
  count at zero.
- [x] **Limit.** `combat.attacks_per_day` in `empyre.json`, default 10. A value of 0 means no
  attacks are allowed.
- [x] **One gate.** The check sits in the combat menu's `run` (`combat/main.py`), before any attack
  module runs. Every attack kind goes through it: armies, palace, nobles, joust, senddiplomat,
  and islands. A refused attack spends no turn and writes nothing.
- [x] **Count.** Every attack counts once, in the menu gate after it runs (`record_attack_count`). The island
  commit does not count, so nothing is counted twice. Superseded the earlier plan to count inside the island
  transaction.

## Schema

`attacksday date`, `attackstoday integer` on `empyre.__player`. Added by an idempotent migration
(`alter table ... add column if not exists`), following the `migrate_*.sql` pattern. The
`empyre.__player` create statement in `player.sql` is updated too, so a fresh install has them.

## Open

- [x] Calendar day is the player's own day: member timezone, UTC fallback (`cae3084`).
- [x] Which calendar day: resolved above (player's timezone). The
  game has no daily reset today; `turncount` is reset by play rules, not by date.
- [x] Offline attacks (`combat/offline.py`) use a separate write path; the gate in `run` covers them
  when they are started from the menu.
- [ ] Bot accounts: deferred. See `attacks-per-day-exemptions.md`.
