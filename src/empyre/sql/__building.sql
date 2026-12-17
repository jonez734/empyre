-- empyre.__building: a facility entity. Each has one bank account and may run
-- with no owner. The owner is an engine member; location is mainland, town, or
-- island:<moniker>. Shop capability and menu route are stored separately.
create table if not exists empyre.__building (
    "moniker" citext not null primary key,
    "kind" text not null,
    "location" text not null,
    "bankaccount" citext not null references bank.__account(moniker) on update cascade,
    "ownermoniker" citext constraint fk_empyre_building_owner references engine.__member(moniker) on update cascade on delete set null,
    "datecreated" timestamptz not null default now(),
    "dateupdated" timestamptz
);

grant all on empyre.__building to web, term, sysop;
