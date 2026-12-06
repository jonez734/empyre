# Enforce the empyre:global message rate limit

Status: open. Waiting for a number from the sysop.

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

1. Set `rate_limit_per_hour` on the `empyre:global` row of `engine.__message_type` when empyre registers the type.
   The value comes from `global_rate_limit()`, and `None` maps to `0` (unlimited).
2. Decide whether the limit applies per sender or to the feed as a whole. The current bbsengine6 limit is per sender.
   News fan-out sends one row per subscriber from the system, so a per-sender limit does not cap the feed. Confirm which
   is wanted before wiring it.
3. Test: `None` and `0` allow unlimited sends; a number refuses sends after the hour's cap and allows them again in the next hour.
4. Live check: with a small cap in `empyre.json`, a burst of news is refused after the cap.

## Open

- The per-sender versus whole-feed question in step 2 needs an answer before step 1 is built.
