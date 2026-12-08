# Forts and cannonballs in combat

Status: open (decision needed). Raised by the user while the island attack flow is being built.

The island attack treats forts and cannons as counts: forts are rows in `empyre.__fort`, and each
fort holds its own cannons in `resources`. Two things are not yet handled:

- [ ] **Forts.** A won fight destroys forts (`combat/island.fight` returns `forts_left`). The live
   `__fort` rows for those forts are not deleted or updated yet, so a destroyed fort would still
   count on the next attack. Needs: delete (or mark destroyed) the fort rows the fight took, inside
   the attack's transaction.

- [ ] **Cannonballs.** The archive loads cannons onto the manifest and fires them in the fight
   (`mdl.emp.delx2.txt`, cannon handling in the island fight). The live fight counts cannons only as
   a strength term (`CANNON_WEIGHT`). Cannonballs as a consumable (spent per round, or per fort
   destroyed) are not modelled. Needs: decide whether cannons are spent in a fight, and if so
   deduct them from the fort rows that fired.

Both affect the island attack's outcome and what the owner keeps afterwards. Do not ship the island
attack to live play until they are decided.
