--\echo ironworks
-- The Iron Works' finite stock (handbook/todo/ironworks-inventory.md). One row per item; the count is what the shop holds.
-- Starting counts come from zoid6.json (ironworks.start_*) at install. A sale takes from it; a sysop restocks it.
create table if not exists empyre.__ironworks (
    "item" text unique not null primary key,
    "count" bigint not null default 0 check ("count" >= 0),
    "dateupdated" timestamptz
);

grant all on empyre.__ironworks to term, sysop;
grant select on empyre.__ironworks to term, web, sysop;

-- The Iron Works' owner (handbook/todo/ironworks-owner.md). One row only: id is fixed at 1. owner is a player moniker,
-- null by default (the shop has no owner until one is set). Kept apart from the per-item stock so the owner is stored once.
create table if not exists empyre.__ironworks_shop (
    "id" integer primary key default 1 check ("id" = 1),
    "owner" citext constraint fk_empyre_ironworks_shop_owner references empyre.__player(moniker) on update cascade on delete set null,
    "dateupdated" timestamptz
);

insert into empyre.__ironworks_shop ("id", "owner", "dateupdated") values (1, null, now()) on conflict ("id") do nothing;

grant all on empyre.__ironworks_shop to term, sysop;
grant select on empyre.__ironworks_shop to term, web, sysop;
