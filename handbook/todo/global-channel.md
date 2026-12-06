# empyre:news, the news feed (renamed from empyre:global)

Status: built. Live-verified against the test database except where noted.

## Design

- **Channel.** `empyre:news` is a restricted channel with no owner, created at startup by
  `global_channel.register`. The `empyre` prefix is registered with its template loader.
- **Who subscribes.** Only empyre players. Empyre registers a players-only subscribe authority, so bbsengine6's
  `can_subscribe` decides. Subscription is stored (`engine.__channel_subscriber`), opt-in, and changed by the member only.
- **What is sent.** Every news entry (`lib.newsentry`), including promotions and the joust and Zircon outcomes. A
  promotion is news; a demotion stays on screen. Each news entry becomes one message per subscriber.
- **Player lifecycle.** Creating a player subscribes them and sends `global_welcome`, which explains mute and
  unsubscribe. A reset removes each subscription before the player row.
- **Mute.** Push-only (bed's live push skips a muted channel). History and pending show everything.
- **Rate limit.** `messages.global_rate_limit_per_hour` in `empyre.json`; `null` (the default) means no cap. The
  setting is read by `global_channel.global_rate_limit`. It is not yet passed to bbsengine6's rate limiter (see Open).
- **Wording.** Templates in `src/empyre/skin/tmpl/`: `global_welcome`, `global_announce`, `news_joust_won`,
  `news_zircon_completed`, `news_zircon_enraged`. Stored news is plain text (`global_channel.render_news` fills
  `{var:...}` and drops colour codes).

## Migration

`global_channel.migrate_existing_players` subscribes every existing player, sends each the announce, and writes one
news entry for the feed. It is a one-off and is not run automatically. Run it once per database.

## Verified live (test database)

- Channel created restricted with no owner.
- Creating a player subscribes them and writes one welcome row.
- The players-only authority allows a player and refuses a stranger.
- A news entry adds one row per subscriber (one subscriber gave one row).
- A promotion, with a pooled player, adds one news row and one feed row.
- The deletion hook removes a player's subscription.

## Open

- **Rate limit is not enforced.** The config is read, but nothing passes it to the bbsengine6 rate limiter. The
  per-channel rate limit in bbsengine6 is set on the `engine.__message_type` row, so the limit should be written there
  when empyre registers the type. Decide whether to do that now or with the first real cap.
- **Migration not run on any real database.** Run `migrate_existing_players` once per database and confirm the announce.
- **Broadcast.** `api/handler.py:1151` still publishes a live `empyre:news` broadcast separately from the stored feed.
  Decide whether it is removed or kept as the live side of the same rows. Until then a connected client can receive a
  message twice.
- **Demotions** are not news. Confirm that stays so.
- **Reset ordering** is verified by a source check and by the deletion hook, not by running `removeplayer` itself.

## Rename

The feed was `empyre:global` and is now `empyre:news`. `sql/migrate_news_channel.sql` renames the channel,
its stored messages and its message type in place. It is idempotent. Subscriptions and mutes follow the channel by id.
The old name is removed, with no alias.

## Live database (zoid6), applied

Applied on 2026-12-06, after a schema-limited backup (`backups/zoid6-empyre-engine-pre-news-rename.dump`):

- `sql/migrate_news_channel.sql`: ran; no `empyre:global` existed, so it changed nothing.
- bbsengine6 window, reply and notify-trigger changes: applied.
- Subscriber and mute tables: applied.
- `empyre:news` registered (restricted, no owner).
- Delivery check: a news item reached a subscriber on `empyre:news`.

Open cleanup: a test member `zz_livecheck` remains in `engine.__member`. Its player row and subscription were removed.
Deleting the member cascades into the `casino` schema, which the empyre operator account cannot write to. Remove it with a
role that has casino rights:

    delete from engine.__member where moniker = 'zz_livecheck';

## SQL audit (live zoid6)

- `empyre.__mercs` and the `empyre.mercs` view were missing from the live database and from the install list. The juice
  bar reads the view. Fixed: `mercs.sql` is installed after the player table, and its `hiredbymoniker` column is `citext`
  to match the player moniker (a `text` column cannot reference it). Applied to the live database; the juice bar query runs.
- `juicebar.py` already reads `empyre.mercs` in both places; no code change was needed. Its matches for `empyre.n` were
  function names and log text, not queries.
