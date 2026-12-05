# Offline attacks (archive behaviour)

Status: offline path built (`src/empyre/combat/offline.py`); online notice is still the courtesy path in
`combat/presence.py`. The attack-routing change that sends a no-answer battle through the offline path is not yet wired.

## Decisions

- A player may be attacked while logged out, as in the archive. The attack reads and writes the target's record.
- An attack locks **both** player rows (attacker and target) with `select ... for update`, in **moniker order**, so
  mutual attacks cannot deadlock.
- The lock waits at most `combat.lock_wait_seconds` (empyre.json, default 5, floor 1). The wait is enforced by Postgres
  `lock_timeout` on the connection, not by polling.
- A lock that cannot be taken in time returns `busy`. Nothing is written and no news is posted. The attacker keeps the
  turn and is asked to try again.
- The attacker cannot attack while another of their attacks is running (both rows are locked).
- The outcome uses the same combat core as an online battle. Only where the two sides live differs.
- An online target may get a notice. The courtesy does not change the outcome: a held battle stops there, and any other
  result goes through the offline path.

## Built

- `combat/offline.py`: `lock_order`, `lock_wait_seconds`, `attack_offline`, `LockBusy`.
- `psycopg.errors.LockNotAvailable` (SQLSTATE 55P03) is the busy signal.
- Tests: `src/tests/test_combat_offline.py` (8 tests: order, wait default and floor, busy writes nothing, one write
  and one news entry, notice does not change the result).
- Live check (test database): a second session held the target row; the attack returned `busy` after 5 seconds with
  the turn kept.

## Open

- **Traceback noise.** bbsengine6's `database.connect` logs the lock error before it is re-raised, so a busy attack
  prints a traceback. The result is correct; the logging is loud. Fix it in bbsengine6's connect path, or suppress it
  for SQLSTATE 55P03.
- **Routing.** A battle the target does not answer must call `attack_offline` (today `pre_battle` still returns `fight`
  to the online path). Wire this in `attackarmy.main`.
- **News entry content.** The current news row stores a one-line summary. The archive writes a richer message; match it.
- **Writing both rows.** `_write_outcome` writes the news entry only. Writing the two player records through
  `Player.update(conn, commit=False)` is still to do, so the outcome changes the stats, not just the log.
