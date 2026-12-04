# Island combat (not built)

Defeating the soldiers on an unowned island is the only way to claim it. Discovery already refuses a claim while
soldiers are present (`island/discover.py`, `claim_blocked`). Nothing defeats them yet, so a defended island can
never be claimed.

## Archive rules (ported in `src/empyre/combat/island.py`)

From `archive/empire6/mdl.emp.delx2.txt:50304-50375` (`rem attack island`), with the island fort and cannon gate from
line 50316 and the ratio from lines 50325-50327:

- **Gate:** the island needs at least 1 fort (`k(13)`) and 3 cannons (`k(14)`), line 50316.
- **Attacker strength:** `rnd(1)*50 + ships*0.05 + nobles*0.002`, line 50329 (`s(.)` ships, `s(3)` nobles).
- **Defender strength:** `rnd(1)*50 + forts*0.05 + cannons*0.002`, line 50330.
- **Round:** the attacker wins when their strength exceeds the defender's, line 50331.
- **Ratio `q`:** 1, or 10/20/50/100 when both sides pass 300/700/2000/4000, lines 50326-50327. The defence in soldier
  terms is `k = forts*10 + island soldiers`, line 50325.
- **Attacker wins a round:** the defender loses `q` forts, line 50334. **Defender wins:** the attacker's soldiers drop
  by `q` (line 50332 `b=b-q`), and an attacker with no soldiers left is ambushed (line 50364).
- **Island taken** when its forts reach zero: one fort is destroyed (50335), and the crew returns with the island's
  goods, serfs, grain, cannons, gold, horses, spices and exports (lines 50336-50352).

Other references used by the instructions text (`src/empyre/data/instructions.md`, "Enemy Island"): forts, cannons
and island soldiers set the enemy's strength; an island with no forts cannot be attacked.

## Still to build

- The caller that applies a `Fight` outcome: remove forts on a win, set island soldiers, and move seized goods.
- Island soldiers: the archive's defence line 50330 has no soldier term; island soldiers (`k(22)`) enter the ratio
  only (line 50325). Confirm how island soldiers should fight before porting them into the round.
- The menu entry for attacking an island (a new `MenuOption` on the island menu).
- Whether a defeated island's soldiers are killed or the island simply becomes claimable.

## Open

- Losing an attack: the archive's ambush (lines 50364-50369) clears the attacking flotilla's forces (`k(x)=0`), then
  removes a random share of the attacker's ships (`k(.)=int(rnd(1)*s(.))`, `s(.)=s(.)-k(.)`) and nobles. It does not
  plunder the island. The port of that branch is not written yet.
