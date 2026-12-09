# Cannon and cannonball transfers between fort, ship and island

Status: open. Decided with the user. Depends on `passenger-ship.md` (tags) and the capacity rule below.

Rules:
- Forts are never loaded onto a ship. Forts are built on an island from timber. Only their cannons and cannonballs move.
- Capacity is in pounds. Cannon 2,666 lb (about 1 ton), cannonball 15 lb, timber 2,000 lb per ton. Timber counts toward the
  same capacity.
- Ship capacity (placeholders, in `empyre.json` under `ship.capacity`): cargo 200,000 lb, carrier 400,000 lb, passenger
  80,000 lb. Read per kind, with code defaults.
- A load that would exceed capacity is refused and changes nothing.
- A ship over capacity may unload but accepts no load until it is back under capacity.
- Cannonball cap per fort: 10 per cannon, so a fort holds at most `cannon_cap` x 10 balls (40 with the current cap of 4).
  Hard-coded for now. Moved to `empyre.json` as `fort.cannonball_cap_per_cannon` in a later step.
- Unload destination, chosen by the player, offered in this order:
  1. each player at the same place (see `player-location.md`), by moniker;
  2. each fort on the ship's island;
  3. island resources (fallback);
  4. cancel.
- Install and unload check the island and the owner, as the cannon transfers do today.

Todo:
- [ ] Add `ship.capacity` (cargo, carrier, passenger) and `ship.weight` (cannon, cannonball, timber per ton) to `empyre.json`, with code defaults. Test a missing key uses the default.
- [ ] Add `ship/capacity.py`: `weight_of(manifest)`, `capacity_for(kind)`, `can_load(manifest, item, amount, kind)`. Refuses with a message when a load would exceed capacity.
- [ ] Test: under the limit passes; over the limit is refused with nothing changed; timber counts; an over-capacity ship unloads but cannot load.
- [ ] Call `can_load` from the generic load (`ship/load.py`) and the cannon install (`transfer_install`).
- [ ] Cannonball fort to ship: mirror `transfer_remove`. Same island and owner checks, capacity check, one transaction for the ship manifest and the fort row.
- [ ] Cannonball ship to fort: mirror `transfer_install`. Same checks, plus the cannonball cap (10 per cannon).
- [ ] Test: install over the cannonball cap is refused with nothing changed.
- [ ] Unload menu on the ship: choose cannons or cannonballs, an amount, and a destination (player, fort, island, cancel).
- [ ] Test: each destination writes the right side in one transaction; cancel changes nothing.
- [ ] Move the cannonball cap to `empyre.json` as `fort.cannonball_cap_per_cannon` (later step).
- [ ] Full empyre suite before each commit.
