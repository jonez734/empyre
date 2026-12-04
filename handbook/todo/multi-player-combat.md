# Multi-player combat (plumbing in place, not live)

## Built

- `combat/lib.py` `Side`: any number of forces (players or islands) fighting as one side. Totals soldiers, reports
  when it is out, and picks the first standing force as the target.
- `combat/lib.py` `round_between_sides`: one round between two sides. The attacker's strongest standing force fights
  the defender's first standing target. Returns the winner and the target.
- `combat/lib.py` `battle_over`: the battle ends when either side has no fighter left.
- A one-against-one battle gives the same result as `round_winner` (tested in `test_combat_multi.py`).

## Not built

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
