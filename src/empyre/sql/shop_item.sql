create or replace view empyre.shop_item as
    select
        i.*,
        timezone(currentmember.tz, i.dateupdated) as dateupdatedlocal
    from empyre.__shop_item as i
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.shop_storage to web, term, sysop;
