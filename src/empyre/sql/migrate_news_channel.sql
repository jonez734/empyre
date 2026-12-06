-- migrate_news_channel.sql
-- Rename the empyre news feed channel from empyre:global to empyre:news, in place. Idempotent: a second run finds
-- no empyre:global rows and does nothing.
--
-- Subscriptions (engine.__channel_subscriber) and mutes (engine.channel_mute) reference the channel by id, so they
-- follow the rename without change. The channel name is also stored on messages (engine.__message.channel, a plain
-- text column) and on the message type (engine.__message_type.type_name); both are updated here, so history stays on
-- the feed it was sent to. Run before any new send.

do $migrate$
begin
    if exists (select 1 from engine.__channel where name = 'empyre:global')
       and not exists (select 1 from engine.__channel where name = 'empyre:news') then
        update engine.__channel set name = 'empyre:news' where name = 'empyre:global';
    end if;
end
$migrate$;

update engine.__message set channel = 'empyre:news' where channel = 'empyre:global';

update engine.__message_type set type_name = 'empyre:news' where type_name = 'empyre:global'
  and not exists (select 1 from engine.__message_type where type_name = 'empyre:news');
