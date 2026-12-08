--\echo mercs
-- The mercs view, with local times in the player's timezone (engine.__member.tz). The table is in __mercs.sql.
create or replace view empyre.mercs as
    select m.*,
        timezone(currentmember.tz, contractstart) as contractstartlocal,
        (contractstart + contractduration) as contractend,
        timezone(currentmember.tz, (contractstart+contractduration)) as contractendlocal
    from empyre.__mercs as m
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.mercs to web, term, sysop;
