# Cannons spent in an island fight

Status: decided in principle (user: cannons get spent; cannons are needed for cannonballs to be useful). The exact
round rule is proposed below and awaits confirmation before it is coded.

## What the archive does (`mdl.emp.delx2.txt:50329-50343`)

- The defender's cannons `k(14)` enter the defence roll only (`50330`).
- A round the attacker loses costs the attacker soldiers `q` (`50332`).
- A round the attacker wins destroys `q` forts (`50334`).
- On a win, the crew takes `k(14)/k(13)` cannons per fort destroyed (`50342`), then `k(14)` is reduced by that.
- Cannons are not spent per round in the archive.

## Decided

- [x] Cannons are spent in a fight (user decision).
- [x] Cannons are the ammunition: there is no separate cannonball resource. The archive has none
      (its only "shot" is a treason execution, `mdl.emp.delx3.txt:171`).
- [x] Cannons are installed in and taken from forts from a ship (`island/main.py`, existing).

## Proposed (not yet confirmed)

- [ ] Each round the attacker **loses**, the island's forts fire: `q` cannons are spent from the island's forts
      (taken from the forts with the most cannons first).
- [ ] A round the attacker **wins** is unchanged: the fort is destroyed, and its cannons are taken as loot
      (archive `50342`), so they are not also spent.
- [ ] If the island runs out of cannons mid-fight, the defence has no cannon strength for the rest of the fight.
- [ ] The defence strength uses the cannons left at the start of each round.

## Open

- [ ] Confirm the proposed round rule, or choose another (for example, spend one cannon per round regardless of
      outcome).
- [ ] Confirm whether a fort destroyed in a win takes its remaining cannons as loot only, or also loses them.
