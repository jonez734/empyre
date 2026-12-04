--\echo fort
-- A fort is built on an island from timber (5 tons per fort, archive mdl.emp.delx2.txt:50215-50219). It is never carried
-- on a ship. Each fort holds its own cannons in "resources" ({"cannons": {"value": n}}), 3 when built.
-- Monikers are "<island moniker> #<n>", with n the next free number for that island.
create table if not exists empyre.__fort (
    "moniker" citext unique not null primary key,
    "islandmoniker" citext not null constraint fk_empyre_fort_islandmoniker references empyre.__island(moniker) on update cascade on delete cascade,
    "resources" jsonb,
    "datebuilt" timestamptz,
    "builtbymoniker" citext constraint fk_empyre_fort_builtbymoniker references empyre.__player(moniker) on update cascade on delete set null
);

grant all on empyre.__fort to term, sysop;

create or replace view empyre.fort as
    select
        f.*,
        timezone(currentmember.tz, f.datebuilt) as datebuiltlocal
    from empyre.__fort as f
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

grant select on empyre.__fort to term, web, sysop;
grant all on empyre.__fort to term, sysop;
