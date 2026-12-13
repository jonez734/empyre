-- empyre.shop: an empyre town shop with its shared record. The record (status, modulepath, owner, bank account, last
-- update) comes from shop.__shop (bbsengine6); the town's location comes from empyre.__shop. Local times are in the
-- viewer's timezone (engine.__member.tz).
-- Dropped and recreated, so the column list follows the two tables. create-or-replace cannot drop a column.
drop view if exists empyre.shop;
create view empyre.shop as
    select
        s.moniker,
        t.location,
        s.bankaccount,
        s.ownermoniker,
        s.status,
        s.modulepath,
        s.dateupdated,
        timezone(currentmember.tz, s.dateupdated) as dateupdatedlocal,
        timezone(currentmember.tz, t.datecreated) as datecreatedlocal
    from shop.__shop as s
    join empyre.__shop as t on (t.moniker = s.moniker)
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.shop to web, term, sysop;
