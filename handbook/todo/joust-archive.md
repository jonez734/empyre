# Joust follows the archive tournament

Status: rebuilt to the archive flow in `src/empyre/combat/joust.py`. Other attacks are not yet audited against the archive
(see the attack audit in the sidebar).

## Archive reference

`archive/empire6/plus_emp6_tourney.lbl`:

- Line 7-9: the joust needs serfs (line 26: fewer than 900 cancels it) and a noble. The horse check is a to-do in the
  archive; our code enforces it, and that stays.
- Line 9: an attacker with more than twice the target's nobles (`en*2<nb`) wins the lance contest.
- Line 17-19 (win): a target noble swears loyalty (attacker +1, target -1), then `goto random_outcome`, so the
  tournament roll still applies.
- Line 21-22 (loss): the attacker's noble is badly injured and joins the target's army (attacker -1, target +1).
  No tournament roll.
- Line 31-33: the 10-way tournament roll (tourney1-10), with the outcomes on lines 36-91.

## Built

- Win: nobles swap, then `tournament_outcome` rolls.
- Loss: nobles swap the other way and the joust ends (no roll).
- Both paths save both players.
- `tournament_outcome` holds the 10-way roll, unchanged in outcome.
- Tests: `src/tests/test_combat_joust_archive.py` (win rolls, loss swap, loss saves). Existing joust tests updated
  where they relied on the old early return or on a fixture that the archive treats as a loss.

## Open

- **Tourney 3 and 4 amounts.** Archive tourney 3 is "Win 1,000 gold" and tourney 4 is "Lose 1,000 gold" in the title,
  but the code on line 52 subtracts `pn-100`. The code is the archive's real behaviour; the title and the code disagree.
  Decide whether to keep 100 or use 1,000.
- **Tourney 10 conditions.** Archive line 90 uses `f%(5)` for shipyards and the message reads `la`; the loss message is
  wrong in the archive. Ours removes a shipyard and 100 acres only when present.
- **Tourney 11 and 12** (timber) are empty in the archive. Not ported.
- **Attack audit.** Palace, ambush, diplomat and dragon are still to check against the archive.
