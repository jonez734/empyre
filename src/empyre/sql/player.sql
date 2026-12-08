--\echo player
-- The player view: the table's columns, with local times in the player's timezone (engine.__member.tz).
-- The table is in __player.sql.
create or replace view empyre.player as
    select
        p.*,
        timezone(currentmember.tz, datelastplayed) as datelastplayedlocal,
        timezone(currentmember.tz, daterankchanged) as daterankchangedlocal
    from empyre.__player as p
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.player to web, term, sysop;
