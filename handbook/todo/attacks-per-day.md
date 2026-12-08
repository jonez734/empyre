# Attacks per day throttle

Status: in progress. Raised by the user: throttle attacks per day, island or otherwise, because
bots can attack repeatedly.

## Design

- [x] Pure rules: day rollover, count, limit (`combat/attacks_per_day.py`, tests `test_attacks_per_day.py`).
- [ ] Schema: two columns on `empyre.__player`, migration, `player.sql`.
- [ ] Gate in the combat menu's `run`, before any attack module.
- [ ] Count on the locked row for island attacks.
- [ ] Count for the other attack kinds in their write path.

Design detail:

- [ ] **Count.** Two columns on `empyre.__player`: `attacksday` (the calendar date the count
  belongs to) and `attackstoday` (attacks made on that date). A new calendar day restarts the
  count at zero.
- [ ] **Limit.** `combat.attacks_per_day` in `empyre.json`, default 10. A value of 0 means no
  attacks are allowed.
- [ ] **One gate.** The check sits in the combat menu's `run` (`combat/main.py`), before any attack
  module runs. Every attack kind goes through it: armies, palace, nobles, joust, senddiplomat,
  and islands. A refused attack spends no turn and writes nothing.
- [ ] **Count on the locked row.** Island attacks count on the attacker's locked player row, in the
  same transaction as the result. The other attack kinds count in their own write path.

## Schema

`attacksday date`, `attackstoday integer` on `empyre.__player`. Added by an idempotent migration
(`alter table ... add column if not exists`), following the `migrate_*.sql` pattern. The
`empyre.__player` create statement in `player.sql` is updated too, so a fresh install has them.

## Open

- [ ] Which calendar day: the server's local day from `datelastplayed`, or the play's own day. The
  game has no daily reset today; `turncount` is reset by play rules, not by date.
- [ ] Offline attacks (`combat/offline.py`) use a separate write path; the gate in `run` covers them
  when they are started from the menu.
- [ ] Bot accounts: whether a sysop exemption is wanted.
