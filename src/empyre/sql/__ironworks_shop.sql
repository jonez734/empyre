--\echo ironworks_shop
-- The Iron Works' owner (handbook/todo/ironworks-owner.md). One row only: id is fixed at 1.
-- owner is a player moniker, null by default.
create table if not exists empyre.__ironworks_shop (
    "id" integer primary key default 1 check ("id" = 1),
    "owner" citext constraint fk_empyre_ironworks_shop_owner references empyre.__player(moniker) on update cascade on delete set null,
    "dateupdated" timestamptz
);

insert into empyre.__ironworks_shop ("id", "owner", "dateupdated") values (1, null, now()) on conflict ("id") do nothing;

grant all on empyre.__ironworks_shop to term, sysop;
grant select on empyre.__ironworks_shop to term, web, sysop;
