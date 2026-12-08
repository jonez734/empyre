--\echo mercs
create table if not exists empyre.__mercs (
    teammoniker text unique not null primary key,
    hiredbymoniker citext constraint fk_mercs_hiredbymoniker references empyre.__player(moniker) on update cascade on delete set null,
    price bigint,
    quantity bigint,
    contractstart timestamptz,
    contractduration interval -- turns instead of time?
);

grant all on empyre.__mercs to term, sysop;


