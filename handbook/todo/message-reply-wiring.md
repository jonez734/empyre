# Message replies: empyre wiring

Depends on bbsengine6 `TODO-message-reply.md`. Nothing here is built until that is.

## Goal

Empyre sends a battle notice that asks the target to reply, and acts on the answer. The wait is bounded by an
empyre config key, not a constant.

## Decisions (settled)

- The notice is sent with `reply=Reply(expect=True, to_one=True, handler="empyre.battle", options=[("C", "Hold"),
  ("R", "Fight")])`. The target answers `C` to hold the battle or `R` to fight now.
- `empyre.battle` is registered at startup (`empyre/startup` or the combat package's init), not imported by name from
  the message.
- The attacker waits for the first reply (group wait rule). For a one-person notice that is the only reply.
- A reply counts only when it is stored. A read does not count (the old wait on `dateread` is replaced).
- No reply within the wait means the battle runs as the archive does (`attackarmy`), unchanged.
- Wait length comes from `empyre.json`:

  ```json
  "messages": { "reply_wait_seconds": 30 }
  ```

  It replaces the hard-coded 30 in `combat/presence.py`. Default 30 when the key is missing; floored at 1.

## Steps

1. Tests first (`src/tests/test_battle_reply.py`):
   - `reply_wait_seconds` default is 30, reads the configured value, and is floored at 1.
   - `C` holds the battle; `R` lets it run now; an invalid key is not stored.
   - No reply within the wait runs the battle.
   - A read without a reply does not hold the battle.
   - An offline target is fought at once and nothing is sent.
2. `combat/presence.py`: send the flagged message; wait on the stored reply through bbsengine6's reply lookup.
3. `combat/attackarmy.py`: `pre_battle` returns `"held"` on `C`, `"fight"` on `R`, timeout, or offline.
4. Register `empyre.battle` at startup.
5. Terminal: show the options from the pushed message; send the key via bed's `message_reply` wire call (see bed
   wiring, below). Handle timeout with a clear message.

## bed wiring (tracked in bed)

- `message_reply` wire type calls `bbsengine6.message.reply_to` for the authenticated member only.
- Push payload includes `reply_required` and `reply_options`.
- Client method `reply(message_id, choice)` in `bed/client/messageservice.py`.

## Open

- Whether `R` ("fight now") should skip the wait entirely, or still wait for the timeout before fighting.
- What the attacker sees when the target holds: a message, a sound, or a status line.
