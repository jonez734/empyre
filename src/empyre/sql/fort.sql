--\echo fort
-- The fort view: the table's columns, with local times in the player's timezone (engine.__member.tz).
-- The table is in __fort.sql.
create or replace view empyre.fort as
    select
        f.*,
        timezone(currentmember.tz, f.datebuilt) as datebuiltlocal
    from empyre.__fort as f
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

grant select on empyre.fort to term, web, sysop;
