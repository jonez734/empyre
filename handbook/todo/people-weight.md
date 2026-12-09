# People and horses: weight (deferred)

Status: deferred. Decided: serfs, nobles, soldiers and horses ride free for now. They do not count toward ship capacity.

Facts:
- Capacity is in pounds (see `cannon-cannonball-ship-transfers.md`). Cannons weigh 2,666 lb, cannonballs 15 lb, timber 2,000 lb
  per ton.
- People and horses have no weight today.

Todo:
- [ ] Decide a weight for a serf, a noble, a soldier, and a horse, in pounds.
- [ ] Decide whether people and horses count toward the same capacity as cargo.
- [ ] Add the weights to `empyre.json` under `ship.weight`, with code defaults.
- [ ] Update `ship/capacity.py` `weight_of` to include them.
- [ ] Decide what happens to a ship already carrying people when the weights are added (flag, do not move).
- [ ] Test: a load of people counts toward capacity once weights exist; with weights at zero, people ride free.
