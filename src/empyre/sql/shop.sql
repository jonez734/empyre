-- empyre.shop: an Empyre Shop capability with its shared commerce record and Building base record. Empyre's Building
-- owns kind, game-world location, owner, and bank account; the menu route remains in empyre.__shop.location. Shop fields
-- for owner/account mirror the Building and are checked by startup. Local times are in the viewer's timezone.
-- Existing output columns are kept in order; Building fields are appended so
-- CREATE OR REPLACE can safely refresh the view during every install.
create or replace view empyre.shop as
    select
        s.moniker,
        t.location,
        s.bankaccount,
        s.ownermoniker,
        s.status,
        s.modulepath,
        s.dateupdated,
        timezone(currentmember.tz, s.dateupdated) as dateupdatedlocal,
        timezone(currentmember.tz, t.datecreated) as datecreatedlocal,
        b.kind as building_kind,
        b.location as building_location,
        b.bankaccount as building_bankaccount
    from shop.__shop as s
    join empyre.__shop as t on (t.moniker = s.moniker)
    join empyre.__building as b on (b.moniker = t.moniker)
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.shop to web, term, sysop;
