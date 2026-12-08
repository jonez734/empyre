-- The Iron Works' finite stock (handbook/todo/ironworks-inventory.md). One row per item.
-- Starting counts come from zoid6.json (ironworks.start_*) at install.
create table if not exists empyre.__ironworks_storage (
    "ironworksmoniker" citext foreign key fk_empyre_ironworks_storage references empyre.__ironworks(moniker) on update cascade on delete cascade,
    "item" text unique not null primary key,
    "count" bigint not null default 0 check ("count" >= 0),
    "dateupdated" timestamptz,
    "price" bigint
);

grant all on empyre.__ironworks_storage to term, sysop;
grant select on empyre.__ironworks_storage to term, web, sysop;

create table if not exists empyre.__ironworks (
    "moniker" citext unique not null primary key,
    "location" text,
    "ownermoniker" citext foreign key fk_empyre_ironworks references empyre.__player(moniker) on update cascade on delete set null,
    "dateupdated" timestamptz,
);

grant all on empyre.__ironworks to term, sysop;
grant select on empyre.__ironworks to term, web, sysop;
