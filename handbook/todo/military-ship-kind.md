# Military ship kind (deferred)

Status: deferred. Decided: a military ship is added later as a fourth ship kind. Until then, military-tagged people and
horses are carried by passenger ships only (horses: refused).

Facts:
- Ship kinds today: `cargo`, `passenger`, `carrier` (`ship/lib.py`, kind menu).
- Tags using `military`: soldiers (`military passenger`), nobles (`passenger military`), cannons and cannonballs
  (`passenger military`), horses (`military`).
- Horses are used in joust and stabled (`HORSESPERSTABLE` in `player.py`), and fed each turn (`harvest.py`).

Todo:
- [ ] Decide what a military ship carries (horses, soldiers, nobles, cannons, cannonballs).
- [ ] Add `military` to the ship kind menu and the `kind` default rules.
- [ ] Give the military kind its own capacity in `empyre.json` (`ship.capacity.military`), with a code default.
- [ ] Decide whether `carrier` carries anything. It carries nothing today.
- [ ] Update the tag checks in `passenger-ship.md` to read the new kind.
- [ ] Test: horses load on a military ship; refused on passenger and cargo.
