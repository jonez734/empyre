# Apply the census to serf counts, one transaction per play

Status: built. Depends on: history-table, island-census. Mainland and island serfs and history commit in one transaction (`before_commit`). Bank entries remain on their own path.
Decision recorded: (a) apply the census.

The archive applies the census to population: `x(19)=x(19)+z(6)` (`mdl.emp.delx1.txt:51140`).
The live report only prints it. This change makes the report change serf counts.

## Behaviour

- Mainland: serfs = serfs + newborn + immigration - starved - natural deaths
  (`z(6) = z(3) + z(5) - j - z(1)`).
- Each island: serfs = serfs + newborn - natural deaths (`z(7) = z(4) - z(2)`), plus
  captured and colony serfs.
- The history rows and the serf changes are written in one transaction per play. If
  any step fails, neither is written.
- The bank entries already go through `bank_transact` and keep their own check.

## Starvation (decision: calculate from underfeeding)

The live code hard-codes `serfsstarved = 0`. The archive computes it from underfeeding
(`j`, `mdl.emp.delx1.txt:51040-51045`):

- `x = mh / pr` where `mh` is the bushels given to serfs and `pr` is the serf need.
- If `x < 1`, starved serfs are `int((pr - mh) / 5) - int(rnd * (pr - mh) / 5 + 30)`,
  floored at 0.
- Starvation applies when `x > 0.8` or `x > rnd`, the archive's survival test; below
  that, the serf population is lost to the rebels ("Overrun By Serfs").

Implement the archive formula with the live `peoplerequire` (serfs * 5 + 1) and the
grain given to serfs. Starvation is part of the census and is applied with the rest.

Islands do not starve in the census (see island-census.md).

## Transaction

    with database.connect(args, pool=pool) as c:
        # 1. write history rows (upsert, same turnts)
        # 2. update empyre.__player.resources (mainland serfs)
        # 3. update empyre.__island.resources (island serfs)
    # commit once, or roll back all three

## Tests (write first)

- [x] Applying the census changes serfs by exactly the net census.
- [x] A second report for the same play does not change serfs again (upsert plus a play
  guard); only the first write per turnts applies serf changes.
- [x] A failure in the history write rolls back the serf change.
- [x] Starvation: with grain below the need, serfs starve by the archive formula; with
  enough grain, zero.
- [x] Islands: serf changes match island births and deaths only.
