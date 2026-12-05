# Multi-player combat (plumbing in place, not live)

## Scope

Combat is at most two parties for now. A `Battle` has exactly two sides (`MAX_SIDES = 2`, `combat/lib.py`). A side may
hold several forces (for example a fleet, or an island's defences), but a third side is refused. Multi-party battles
are future work and are listed below.

## Built

- `combat/lib.py` `Battle`: two sides, refused for any other count. `over()` reports when the battle has ended.
- `combat/lib.py` `Side`: any number of forces (players or islands) fighting as one side. Totals soldiers, reports
  when it is out, and picks the first standing force as the target.
- `combat/lib.py` `round_between_sides`: one round between two sides. The attacker's strongest standing force fights
  the defender's first standing target. Returns the winner and the target.
- `combat/lib.py` `battle_over`: the battle ends when either side has no fighter left.
- A one-against-one battle gives the same result as `round_winner` (tested in `test_combat_multi.py`).

## Not built

- **More than two parties:** a third side is refused by design for now. Lifting that limit is a new decision.
- **Menus:** combat still runs one attacker against one defender. No UI for choosing several defenders or several
  attackers.
- **Write-back:** outcomes are not applied to each force's owner. Each player or island must be saved separately.
- **Turn order:** no rule for which side acts first in a round, or how many rounds a turn allows.
- **Alliances:** no record of who fights on which side, or whether a player may join a battle already under way.
- **Island forces:** islands as defenders in a shared battle depend on island combat being finished
  (see `handbook/todo/island-combat.md`).

## Open questions

- Should a round hit the weakest or the strongest defender? The plumbing currently uses the first standing one.
- Can a player join a battle they were not part of, and at what cost?
- Does the archive have any multi-party combat to port, or is this new design?
