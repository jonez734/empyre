# Island combat (not built)

Defeating the soldiers on an unowned island is the only way to claim it. Discovery already refuses a claim while
soldiers are present (`island/discover.py`, `claim_blocked`). Nothing defeats them yet, so a defended island can
never be claimed.

## Archive rules to port

From `archive/empire6/mdl.emp.delx2.txt` (the island attack) and the island section of `delx3.txt`:

- Attacking an island uses the attacker's ships, nobles and soldiers as the attacking force. The island's forts,
  cannons and island soldiers set the defence (instructions: "Forts, cannons, and island soldiers set the enemy's
  strength").
- An island with no forts cannot be attacked (instructions). Confirm against the archive before porting.
- Winning destroys one of the island's forts and seizes the island's goods (serfs, grain, cannons, horses, timber,
  exports, spices, gold). Losing damages the expedition in proportion to the fort's strength. Losing the whole
  expedition is rare.

## What it needs

- The attacking force: ships at the island (`ship.lib.count` / `empyre.__ship`), nobles and soldiers on board
  (`manifest`).
- The defence: `resources["soldiers"]` and the island's `__fort` rows (with `resources["cannons"]`).
- Outcome writes: remove a fort row on a win; set island `soldiers` down; on a win with no soldiers left, the
  island is free to claim (`claim_blocked` returns False).
- A combat menu option on the island menu (the menu already has A and S; combat would be a new letter).

## Open

- Exact strength formula and the odds of a win (the archive's formula is in `delx2.txt`, not yet read for islands).
- Whether a defeated island's soldiers are killed or the island simply becomes claimable.
- Whether an island's goods are seized on a win before it can be claimed.
