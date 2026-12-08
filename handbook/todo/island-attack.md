# Island attack: what is built and what is left

Status: rules and lock-and-commit built and tested against zoid6test. Not playable yet.

## Built

- `combat/island.py` (fight rounds, from the archive) and `combat/island_attack.py` (the
  attack plan: target checks, win loot, loss stock share). Tests: `test_island_attack.py`,
  `test_island_attack_flow.py`.
- `combat/island_commit.py`: `attack_island(args, attacker, islandmoniker)`. Locks the island,
  its forts, then the two players in moniker order; resolves; writes every change on one
  connection and commits once. A lock timeout returns `busy` and writes nothing. Any error
  rolls the attack back. Test: `test_island_attack_commit.py` (6 tests, zoid6test).

## Left to do

- [x] **Combat menu entry: built, gated off.** Option I (Attack Island) appears only when
   `combat.island_attack_enabled` is true in `empyre.json`. The flag is absent, so it is off.
   Do not enable it until item 2 is decided. Tests: `test_combat_island_option.py`.
- [ ] **Forts and cannonballs** (`handbook/todo/forts-and-cannonballs.md`):
      - [ ] Cannons are counted only as a strength term; they are not spent or removed.
      - [ ] Forts destroyed in a win are deleted; a loss does not damage the forts. Confirm the
     archive's behaviour for partial damage, if any.
- [ ] **Attack messages.** Attacker and owner get a result screen. The news entry is written,
   but no message is shown to either player yet.
- [x] **Turn cost: built.** An island attack costs one turn, win or lose, spent on the locked
   attacker row in the same transaction (`island_commit._apply`). A busy lock or a refused
   attack keeps the turn. `attackisland` refuses at the daily cap (`has_turn_left`). Purpose:
   throttle how often a player can attack, including bots. Tests: `test_island_attack_commit.py`,
   `test_island_attack_turn.py`.
- [ ] **Live check.** Run the attack in a connected session against zoid6test, including a real
   `busy` lock from a second session.
- [ ] **Lock wait config.** `combat.lock_wait_seconds` comes from `empyre.json`; confirm the
   default is right for island attacks.
