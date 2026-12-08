create or replace view empyre.shop as
    select
        s.*,
        timezone(currentmember.tz, s.dateupdated) as dateupdatedlocal
    from empyre.__shop as s
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.shop to web, term, sysop;
