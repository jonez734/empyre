# empyre.player view and column name drift

Status: found while applying the attacks-per-day migration. Needs a decision before the view is changed.

The repo defines the `daterankchanged` column in `sql/player.sql`, but the live tables disagree:

- [x] `zoid6`: `empyre.__player` has `datepromoted`. The `empyre.player` view refers to `datepromoted`.
- [x] `zoid6test`: `empyre.__player` has `daterankchanged`, and its view is out of date.
- [ ] Decide the canonical name (`daterankchanged` in the repo, or `datepromoted` live). A rename on `zoid6` needs a migration that is safe to re-run.
- [ ] Recreate `empyre.player` so it includes `attacksday` and `attackstoday`. The view is built with `p.*`, so it keeps the columns it had at creation, and Postgres will not rename view columns with `create or replace`. A drop and recreate is needed. Nothing depends on the view; the grants are `empyre_member`, `sysop`, `term`, `web` (select) and `term`, `sysop` (all on the table).
- [ ] Do not re-run any migration that recreates the view until the column name is decided. Doing so on `zoid6` failed once and left the view missing for a moment; it was restored by hand.

Current state: `attacksday` and `attackstoday` exist on `zoid6` and `zoid6test`. The `empyre.player` view does not show them yet, so `load()` reads the table, not the view, for the attack fields.
