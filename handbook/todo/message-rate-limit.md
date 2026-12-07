# Enforce the empyre:news message rate limit

Status: partly built. The shared per-minute budget is coded and unit-tested, but a live run found a blocking bug (below).

## Current state

- `messages.global_rate_limit_per_hour` is read from `empyre.json` by `global_channel.global_rate_limit`. A missing or
  `null` value means no cap, which is the default.
- Nothing passes that value to bbsengine6. The limit is not enforced yet.

## How bbsengine6 enforces it

- The limit is per message type: `engine.__message_type.rate_limit_per_hour`, read by `message/dal/ratelimit.py`.
- A value of `0` means unlimited, and the count is kept per sender, per type, per hour
  (`engine.__message_rate_limit`).
- The rate limit is checked by `message.service` before a send, and a refused send returns a rate-limited result.

## Work to do

1. Set `rate_limit_per_hour` on the `empyre:news` row of `engine.__message_type` when empyre registers the type.
   The value comes from `global_rate_limit()`, and `None` maps to `0` (unlimited).
2. Decide whether the limit applies per sender or to the feed as a whole. The current bbsengine6 limit is per sender.
   News fan-out sends one row per subscriber from the system, so a per-sender limit does not cap the feed. Confirm which
   is wanted before wiring it.
3. Test: `None` and `0` allow unlimited sends; a number refuses sends after the hour's cap and allows them again in the next hour.
4. Live check: with a small cap in `empyre.json`, a burst of news is refused after the cap.

## Open

- The per-sender versus whole-feed question in step 2 needs an answer before step 1 is built.

## Built

- `global_channel.feed_rate_limit_per_minute` reads `messages.global_rate_limit_per_minute` from `empyre.json`. Unset or
  `null` means no cap, which is the default.
- `global_channel.reserve_feed_slot` takes one slot from bbsengine6's atomic `try_reserve`, on the `empyre:news` type.
- `publish_news` reserves one slot before fan-out. A refused item writes no feed rows and logs a warning. The news table
  entry is written by `newsentry` and is never rate-limited.
- bbsengine6: the per-type window (`rate_limit_window_seconds`, default 3600). Empyre's feed type is set to a minute window
  by the sysop on the `engine.__message_type` row.
- Tests: `src/tests/test_global_feed_budget.py`.

## Blocking bug (found by a live run)

The shared budget reserves under the sender `empyre-feed`. That moniker is not an `engine.__member` row, so
`engine.__message_rate_limit` rejects it on `fk_msg_rate_sender`. With a cap set, every feed item would fail. The unit
tests did not catch it because they stub the reservation. The default (no cap) never reserves, so the live system is not
affected today.

`empyre_member` is not a valid key. It is a NOLOGIN Postgres group role that grants permissions to provisioned players
(`sql/empyre_member_role.sql`). The rate-limit foreign key references `engine.__member`, and no member row named
`empyre_member` exists, so it fails the same way `empyre-feed` does.

Options, for the sysop to choose:

1. **Reserve under the reserved `sysop` moniker.** bbsengine6 already reserves that name (`RESERVED_MONIKERS`), so no
   player can take it. The row must exist as a member, which needs a one-time setup step.
2. **Give the feed its own member row** created by an empyre setup step, with the grants and login data that implies.

Until one is chosen, keep `messages.global_rate_limit_per_minute` unset. Do not set it.

## Open

- Choose option 1 or 2 above, then re-run the live burst check (five items against a cap of two: all five news entries
  stored, feed rows only for the two allowed items).

## Rename

The feed was `empyre:global` and is now `empyre:news`. `sql/migrate_news_channel.sql` renames the channel,
its stored messages and its message type in place. It is idempotent. Subscriptions and mutes follow the channel by id.
The old name is removed, with no alias.

## Resolved: app identity

- The feed budget now reserves under `empyre:message`, a namespaced member created by bbsengine6's
  `ensure_app_identity`. It is created by `empyre --install` and was created on the live database (one row, idempotent).
- A live burst of five against a cap of two stored all five news items and sent two items to the six subscribers.
- The sender `empyre-feed` is retired. The `empyre_member` role was never a valid key.
- casino uses the same helper with `casino:message`, to be added to casino's install.
