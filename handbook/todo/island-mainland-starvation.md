# Starvation from underfeeding (mainland)

Status: decided, implemented in census-applied-to-serfs. Kept as its own note because
the live code has been wrong here since the report was first written.

## Problem

`endofturnreport.py` sets `serfsstarved = 0` and never computes starvation. Underfeeding
has no effect on serfs in the report.

## Archive rule

`mdl.emp.delx1.txt:51040-51045`:

- `x = mh / pr`: bushels given to serfs over the serf need.
- If `x < 1`, starved = `int((pr - mh) / 5) - int(rnd * (pr - mh) / 5 + 30)`, floored at 0.
- The population survives while `x > 0.8` or `x > rnd`; otherwise an overrun happens
  (`51050-51080`: half the land, grain, and nobles lost).

## Scope

- [x] Mainland only. Island underfeeding is separate (archive `delx2`, "Island Is Famished").
- Starvation is an input to the mainland net census and is applied by
  census-applied-to-serfs.
- [ ] The overrun branch (half the empire) is not part of this change. Record it as a
  follow-up if you want it.

## Tests

- [x] Enough grain: starved is 0.
- [x] Short grain: starved matches the archive formula for fixed random values.
- [x] The census net uses the starved count.
