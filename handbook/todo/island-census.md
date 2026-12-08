# Per-island census in the end of turn report

Status: built, except captured hook. Depends on: history-table, endofturnreport-rename.
- [ ] Captured hook (needs island attack live).
- [x] Colony hook (explore outcome 3, `88021a6`).
Blocks: census-applied-to-serfs.

The end of turn report currently computes the census only for the mainland
(`endofturnreport.py`). Each island has no census, so its population never changes.

## Archive rules

From `archive/empire6/mdl.emp.delx1.txt:51090-51150` and `delx2.txt`:

- Island births `z(4)` and island deaths `z(2)`: random draws scaled by island serfs
  (`x(20)`). Mainland births and deaths are `z(3)` and `z(1)`.
- No immigration on islands. The archive has none (`z(5)` is mainland only).
- Island starvation is not part of the census. Island underfeeding is handled in
  `delx2` ("Your Island Is Famished"); see island-starvation work below.
- Captured serfs come from enemy-island wins (`empire docs.txt`, "ENEMY ISLAND"): a
  defeated island's serfs move to the attacker. Shown as a separate line.
- The colony outcome (`isle3`, lost colony) adds 250 serfs. Shown as a separate line
  (confirmed: yes).

## Report layout

For each island owned by the current player, in name order (`island_monikers_for`):

    Island <moniker>
      Serfs at start
      Newborn serfs
      Natural deaths
      Captured serfs
      Colony serfs
      Serfs at end

Then one total row summing each column across the player's islands. Only the current
player's islands are shown. A player with no islands gets no island section.

## Compute on demand

Counts are calculated when the report runs from current serfs. They are not kept
between plays. Each play's values are written to `empyre.__history`
(subjecttype 'island') by census-applied-to-serfs.

## Captured and colony sources

- Captured: when an enemy-island attack succeeds, the attacker's history records the
  captured serfs under the target island. Needs a hook in `combat/island.py`.
- Colony: the isle3 outcome in the sailing encounter records 250 serfs on the
  island that receives them. Needs a hook where isle3 is applied.

## Tests

- [x] A player with two islands gets two island sections and a total row.
- [x] A player with no islands gets no island section and no total.
- [x] Island births and deaths use the island formulas, not the mainland ones.
- [x] Captured and colony appear on their own lines.
- [x] Totals equal the sum of the per-island rows.
