-- empyre.shop: the Iron Works town row. The owner is not here; it lives in the shared shop record (shop.__shop).
create or replace view empyre.shop as
    select
        s.moniker,
        s.location,
        s.status,
        s.dateupdated,
        s.modulepath,
        timezone(currentmember.tz, s.dateupdated) as dateupdatedlocal
    from empyre.__shop as s
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.shop to web, term, sysop;
