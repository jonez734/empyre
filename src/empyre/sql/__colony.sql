--\echo colony
create table if not exists empyre.__colony (
    name text unique not null primary key,
    foundermoniker citext not null constraint fk_empyre_colony_founderid references empyre.__player(moniker) on update cascade on delete set null,
    islandname citext not null constraint fk_empyre_colony_islandname references empyre.__island(moniker) on update cascade on delete set null,
    resources jsonb,
    datefounded timestamptz,
    status text
--    navigator boolean
);

--grant all on empyre.__colony to :bbs;



grant all on empyre.__colony to term, sysop;
