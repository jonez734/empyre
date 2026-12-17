# Offline attacks (archive behaviour)

Status: offline path built and verified live (locks both rows, writes both records, posts news). Losses are not yet
applied, and the no-answer routing is not yet wired (see Open).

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
- **Applying losses.** Both records are now written through `Player.update(conn=conn, commit=False)` on the locked
  connection, and verified live. The round's losses are not yet applied to soldiers or land: the combat core picks a
  winner only. The rule for losses on an offline attack is still to confirm against the archive.
- **Build from the locked connection.** `_lock_and_load` builds the players with `conn=` so reads stay in the same
  transaction. A player row with null `resources` fails to build; game-created players always have it.
