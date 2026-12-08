--\echo island
-- The island view: every island column, plus the discovery time in the player's timezone (engine.__member.tz).
-- The table is in __island.sql.
create or replace view empyre.island as
    select
        i.*,
        timezone(currentmember.tz, i.datediscovered) as datediscoveredlocal
    from empyre.__island as i
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

grant select on empyre.island to term, web, sysop;
