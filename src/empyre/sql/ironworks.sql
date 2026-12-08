--\echo ironworks
-- The Iron Works' finite stock (handbook/todo/ironworks-inventory.md). One row per item; the count is what the shop holds.
-- Starting counts come from empyre.json (town.ironworks.start_*) at install. A sale takes from it; a sysop restocks it.
create table if not exists empyre.__ironworks (
    "item" text unique not null primary key,
    "count" bigint not null default 0 check ("count" >= 0),
    "dateupdated" timestamptz
);

grant all on empyre.__ironworks to term, sysop;
grant select on empyre.__ironworks to term, web, sysop;
