-- empyre.building: the building table with the update time in the viewer's timezone (engine.__member.tz).
create or replace view empyre.building as
    select
        b.moniker,
        b.kind,
        b.location,
        b.bankaccount,
        b.ownermoniker,
        b.datecreated,
        b.dateupdated,
        timezone(currentmember.tz, b.dateupdated) as dateupdatedlocal,
        timezone(currentmember.tz, b.datecreated) as datecreatedlocal
    from empyre.__building as b
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.building to web, term, sysop;
