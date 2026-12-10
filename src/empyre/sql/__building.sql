-- empyre.__building: a building (a sawmill, for now). Each has its own bank account and may run with no owner. The owner, when
-- set, is an engine member (like shop.__shop); a building does not need an empyre player. location is mainland or island:<name>.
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
