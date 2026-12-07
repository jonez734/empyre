# Quest: Ask the Mermaid of the Reef (built)

Status: built and runnable. Its reward amounts are a design choice, not from the archive.

## Design

- **Story.** Ships break up on the rocks of a guarded reef. A mermaid keeps the reef and bargains with those who come honestly
  for the wrecks.
- **Gate.** A d20 won on 1-5, the archive's rule for the early quests (`mdl.emp.delx3.txt:50419`), the same as the other
  quests 1-8.
- **Reward on success.** 10 tons of timber from the wrecks (the cost of two forts, from the instructions) and 5,000 gold through
  the bank. Gold is the bank's ledger, so the reward uses bbsengine6's bank path.
- **Failure.** Nothing is granted. The mermaid turns the player away.

## Files

- `src/empyre/quests/mermaid/main.py`: the gate and the two grants.
- `src/empyre/quests/mermaid/{description,success,fail}.md`: the text.
- `src/empyre/quests/main.py`: the quest is in the menu as runnable.
- Tests: `src/tests/test_mermaid_quest.py`. The runnable set in `test_quest_folders.py` includes `mermaid`.

## Verified

- Live, against `zoid6test`: a winning quest moved a player from 0 to 10 timber and from 0 to 5,000 coins, saved to the database.
- Empyre suite: 1284 pass.

## Open

- The amounts (10 tons, 5,000 gold) are my choice. Change them in `main.py` if the sysop wants different rewards.
- The mermaid's "honest" bargain is flavour only; the outcome is the d20 roll, as for the other quests.
