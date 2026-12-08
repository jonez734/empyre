--\echo newsentry
-- The newsentry view, with local times in the player's timezone (engine.__member.tz). The table is in __newsentry.sql.
create or replace view empyre.newsentry as
    select
      ne.*,
      timezone(currentmember.tz, ne.datecreated) as datecreatedlocal
    from empyre.__newsentry as ne
    left join engine.__member m on (m.moniker = ne.membermoniker)
    left join empyre.__player p on (p.moniker = ne.playermoniker)
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

grant select on empyre.newsentry to web, term, sysop;
