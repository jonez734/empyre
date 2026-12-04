# Sail, sea grid, and island discovery

## Decisions

- **Sail moves the ship's `location`** between `mainland`, named seas (`sea:north`, `sea:south`, `sea:east`), and any island row in `empyre.__island`.
- **Navigator required.** A ship with no navigator cannot sail.
- **Status:** `sailing` while at sea, `docked` at a port (`mainland` or an island).
- **Discovery:** at sea, a 1-in-6 sighting roll (archive `mdl.emp.delx2.txt:50500-50502`, `usr(30)+1 > 5`). On a sighting, the player chooses explore (`E`) or continue (`C`). Explore rolls the archive's six outcomes (`usr(6)`, `mdl.emp.delx2.txt:50533-50600`). The 90,000-gold chest is outcome 1.
- **Claim cost:** coins = 1000 + `fraction(201)`, so 1000 to 1200. Paid through `bank.BankService.remove_funds`, like other coin spends.
- **Claiming** creates an `empyre.__island` row: `playermoniker`, `discoveredbymoniker`, `datediscovered`, `location` (the sea where it was found), and `resources = {"serfs": {"value": 10}}`.
- **Any island, regardless of ownership.** A ship can sail to any island row.
- **Island soldiers block a claim** until island combat exists. Island combat is not in this change.
- **Quest 6 (`islandofspice`) fires on arrival at a sea.** A mermaid quest is not built: it needs a story and reward first.

## Schema

- `empyre.__island`: add `location text`.
- Existing databases: `ALTER TABLE empyre.__island ADD COLUMN location text;`

## Steps

1. [x] Failing tests: `src/tests/test_ship_sail.py`, `src/tests/test_island_discover.py`.
2. [x] `src/empyre/ship/sail.py` replaces the stub.
3. [x] Discovery in `src/empyre/island/discover.py`; `getresource(args, moniker, "serfs")` in `src/empyre/island/lib.py`.
4. [x] Island of Spice runs on sea arrival (`on_sea_arrival`).
5. [x] `location` added to `empyre.__island` (`sql/island.sql`).
6. [x] Suite: no new failures against the baseline. The `bed`-dependent and database tests were already failing and are not in this change.

## Not yet wired

- Discovery is not called from the voyage. `discover.sighting` and `discover.claim_cost` exist and are tested, but no sailing code calls them, and the explore/claim flow (the menu prompt and the coin spend through the bank) is not built. That needs the bank path and a DB-backed test.
- `Player.adjust()` now calls `islandlib.getresource(args, moniker, "serfs")`, so points and the win test count island serfs. Discovery is still not wired, so real players stay at 0 until it is.

## Open

- **Island combat:** island soldiers block the claim. Not built.
- **Mermaid quest:** story and reward needed before it can be built.
- **Existing sail tests** (`src/tests/test_ship_sail_not_yet.py`, `test_ship_lifecycle.py`) assert the stub's `False`. They change to match the new rule.


## Discovery gaps: closed

- Ships at sea for a sighting are counted from `empyre.__ship` (sailing ships other than the arriving one, plus it), not hard-coded to 1.
- An island at the sea with no owner is explored first. If it has soldiers it cannot be claimed (island combat, not built, is what defeats them). A new island is sighted only when none is at the sea.
