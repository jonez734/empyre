# Message replies: empyre wiring

Depends on bbsengine6 `handbook/todo/message-reply.md`. Nothing here is built until that is.

## Goal

Empyre sends a battle notice that asks the target to answer, and acts on the answer. Invalid answers get a retry, a
bounded wait, and a message to both sides when the battle is fought without a valid answer.

## Decisions (settled)

- **Option keys are defined by empyre**, not by the framework:
  `options=[("yes", "Hold the battle", ["y"]), ("no", "Fight now", ["n"])]`. `yes` holds the battle; `no` fights now.
  Aliases `y` and `n` map to those keys. Matching is trimmed and case-insensitive.
- **Notice:** `Reply(expect=True, to_one=True, handler="empyre.battle", options=...)`. `to_one` is set because a battle
  has one target. `reply_once` is **not** set on the notice, so the target can send more than one invalid reply
  (see bbsengine6 todo: `reply_once` allows one reply per sender).
- **Free text:** a reply that is not `yes` or `no` arrives with `choice=None` and `body` set. It is an invalid
  answer, handled by the retry rule below.
- `empyre.battle` is registered at startup (`empyre/startup` or the combat package's init), not imported by name from
  the message.
- A reply counts only when it is stored. A read does not count.
- **Wait is fixed.** The wait starts at the notice and is not restarted by invalid replies, so a battle cannot run past
  its timeout.

## Retry rule

- On a reply with `choice is None`, the handler sends the target "Please answer yes or no" as a child message of the
  notice, and the wait continues.
- The invalid count is the number of replies in `thread(notice_id)` with `choice is null`.
- After `messages.reply_max_invalid` invalid replies (default 3), the handler stops waiting and the battle runs as the
  archive does (`attackarmy`). Replies after that are refused.
- The count is per notice. A new battle starts with a fresh count.

## Outcomes and notices

The battle outcome has a `reason`, set by the handler:

| reason | When | Attacker is told | Target is told |
|--------|------|------------------|----------------|
| `answered_hold` | valid `yes` within the wait | the battle is held | the battle is held |
| `answered_fight` | valid `no` within the wait | the battle is fought now | the battle is fought now |
| `timed_out` | no valid answer before the wait ends | no answer, so the battle was fought | no answer came in, so the battle was fought |
| `invalid_limit` | `reply_max_invalid` invalid replies | the target gave N invalid replies, so the battle was fought | no valid answer after N tries, so the battle was fought |
| `offline` | target has no session | the battle was fought (target offline) | nothing sent |

- Both notices are child messages of the battle notice, so the thread records what each side was told.
- The reason is computed once and used in both messages, so the two sides cannot disagree.
- A reply after the battle has run is refused.

## Config (`empyre.json`)

```json
"messages": { "reply_wait_seconds": 30, "reply_max_invalid": 3 }
```

- `reply_wait_seconds` replaces the hard-coded 30 in `combat/presence.py`. Default 30, floored at 1.
- `reply_max_invalid` defaults to 3, floored at 1.

## Steps

1. Tests first (`src/tests/test_battle_reply.py`):
   - Config defaults (30, 3) and reading configured values; floors at 1.
   - `yes` holds (`answered_hold`); `no` fights now (`answered_fight`); an alias (`y`) maps to `yes`.
   - One invalid reply then `yes` holds, with no failure messages.
   - Three invalid replies produce `invalid_limit`, and both sides are messaged with the reason.
   - No reply within the wait produces `timed_out`, and both sides are messaged.
   - A reply after the battle has run is refused.
   - An offline target is fought at once with reason `offline`, and nothing is sent.
   - A read without a reply does not hold the battle.
2. `combat/presence.py`: send the notice; wait on stored replies through bbsengine6's thread lookup.
3. `combat/attackarmy.py`: `pre_battle` returns `"held"` on `answered_hold`, `"fight"` otherwise, and carries the reason.
4. Register `empyre.battle` at startup.
5. Terminal: show the options and the target's notice; send the reply via bed's `message_reply` wire call (see bed
   wiring, below); show "Please answer yes or no" on an invalid reply.

## bed wiring (tracked in bed)

- `message_reply` wire type calls `bbsengine6.message.reply_to` for the authenticated member only.
- Push payload includes `reply_required`, `reply_options` (key, label, aliases) and `reply_free_text`.
- Client method `reply(message_id, text)` in `bed/client/messageservice.py`. The text is sent as typed, not pre-matched,
  so free text reaches the handler.

## Open

- Whether `no` ("fight now") should skip the wait entirely, or still wait out the timeout before fighting.
- What the attacker sees while waiting: a status line, a sound, or nothing.

## Battle wording as template files (decided)

- The battle notice and each outcome notice are separate `.tmpl` files under `src/empyre/skin/tmpl/`:
  `battle_notice.tmpl`, `battle_answered_hold.tmpl`, `battle_answered_fight.tmpl`, `battle_timed_out.tmpl`,
  `battle_invalid_limit.tmpl`, `battle_offline.tmpl`.
- These hold io echo markup, using `{var:empyre.attackermoniker}` (and other `empyre.` names) for values. They are
  rendered by `io.echo` through `message.show`, not by Smarty.
- Loaded with `importlib.resources.files("empyre") / "skin" / "tmpl" / name`, so they work from source and from an
  installed wheel. `[tool.setuptools.package-data]` in `src/pyproject.toml` gets `skin/tmpl/*.tmpl`.
- `presence.py` keeps the names; the wording moves out of inline strings. A pending notice keeps the text it was
  sent with.
- Also fix the existing gap in the same change: `data/*.md` (for `instructions.md`) is missing from package data.
- Tests: each file loads; a missing file raises a clear error; the built wheel contains every `.tmpl`.
