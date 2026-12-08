create or replace view empyre.shop_storage as
    select
        s.*,
        timezone(currentmember.tz, s.dateupdated) as dateupdatedlocal
    from empyre.__shop_storage as s
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.shop_storage to web, term, sysop;
