# Broadcast news to empyre:news (one path)

Status: done.

## Decision

News reaches players through one path: the stored feed on `empyre:news`. `global_channel.publish_news` writes one
message per subscriber, and bed's push delivers those rows to each connected member. News is not also published on the
live channel, so a connected player never receives the same item twice.

The live `empyre:news` broadcast in `api/handler.py` (`handle_broadcast`) carries player chat only. News never travels there.

## Verified

- A news row on `empyre:news` produces a NOTIFY for the subscriber, with the channel named, against the test database.
  bed's push forwards that notify to the member's session.
- `publish_news` writes stored rows and calls no live publish (`test_news_single_path.py`).
- The broadcast handler's docstring records the single path.

## Not verified

- A connected terminal or web client actually displays the pushed row. That needs a real sign-in.

## Open

- Chat (`chat_message`) still uses the live channel. It is not news and is out of scope here.

## Rename

The feed was `empyre:global` and is now `empyre:news`. `sql/migrate_news_channel.sql` renames the channel,
its stored messages and its message type in place. It is idempotent. Subscriptions and mutes follow the channel by id.
The old name is removed, with no alias.
