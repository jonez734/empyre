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

1. Failing tests: sail moves location and status; a non-navigator is refused; claim cost is in range; `getislandserfs` sums owned islands.
2. Implement `src/empyre/ship/sail.py` (replaces the stub).
3. Implement discovery in `src/empyre/island/discover.py`.
4. Wire Island of Spice to the sea-arrival hook.
5. Add `location` to `sql/island.sql`.
6. Run the test suite.

## Open

- **Island combat:** island soldiers block the claim. Not built.
- **Mermaid quest:** story and reward needed before it can be built.
- **Existing sail tests** (`src/tests/test_ship_sail_not_yet.py`, `test_ship_lifecycle.py`) assert the stub's `False`. They change to match the new rule.
