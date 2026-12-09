# Passenger ship: tags, enforcement, and boarding

Status: open. Decided with the user. Code changes come after this todo is committed.

Rules:
- A passenger ship carries people (serfs, nobles, soldiers) and cannons and cannonballs, for defence at sea.
- A resource may go on a ship only when the ship's kind appears in the resource's tag words. Enforced on every load.
- Wrong-type loads are refused and change nothing.
- Existing wrong-type cargo is left in place and flagged. It is not moved.
- People ride free for now (see `people-weight.md`).
- Military ship kind is deferred (see `military-ship-kind.md`). Until then military-tagged people ride passenger ships.

Tag table (`player.py` resource tags):

| Resource | Tag | Carried by today |
|---|---|---|
| serfs | `passenger` | passenger |
| nobles | `passenger military` | passenger |
| soldiers | `military passenger` | passenger |
| horses | `military` | none, so loads are refused until military exists |
| cannons | `passenger military` | passenger |
| cannonballs | `passenger military` | passenger |
| spices | `cargo` | cargo |
| timber | `cargo` | cargo |

Todo:
- [ ] Fix the `millitary` spelling to `military` in the resource tags, with a test that no tag contains `millitary`.
- [ ] Add the cannonball tag `passenger military`.
- [ ] Add the timber tag `cargo`, and a test that timber loads only onto a cargo ship.
- [ ] Add the horses tag `military`, if no horses tag exists.
- [ ] Nobles tag becomes `passenger military`. Test it.
- [ ] Write a tag-check function that reads a resource's tag words and the ship kind, and returns a refusal message or None.
- [ ] Enforce the tag check on the generic load path (`ship/load.py`). Test: serfs refused on cargo, spices refused on passenger, a matching load passes.
- [ ] Enforce the tag check on the cannon install path (`fort/lib.py` `transfer_install`) and the new cannonball transfers.
- [ ] Enforce the tag check on player boarding (see `player-location.md`): a player may board only a ship whose kind carries the people they bring.
- [ ] Flag, do not move, existing wrong-type cargo on a ship (report it in the ship screen). Test that nothing on the manifest changes.
- [ ] Confirm the tag check runs before the capacity check, so a wrong-type load gets the tag message.
- [ ] Full empyre suite before each commit.
