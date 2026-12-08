--\echo colony
-- The colony view, with local times in the player's timezone (engine.__member.tz). The table is in __colony.sql.
create or replace view empyre.colony as
    select 
      c.*,
--      founder.moniker as foundermoniker,
      timezone(currentmember.tz, c.datefounded) as datefoundedlocal
    from empyre.__colony as c
    left join empyre.__player as founder on (founder.moniker = c.foundermoniker)
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

grant select on empyre.colony to term, web, sysop;
