-- Island key column: name -> moniker, and the columns island.sql adds (location, acres). Idempotent: each step runs only
-- when its old state is present. The island key rename carries the colony foreign key with it (Postgres follows the
-- column), so empyre.__colony keeps its constraint. Re-running is safe.
do $$
begin
    if exists (select 1 from information_schema.columns
               where table_schema = 'empyre' and table_name = '__island' and column_name = 'name')
       and not exists (select 1 from information_schema.columns
               where table_schema = 'empyre' and table_name = '__island' and column_name = 'moniker') then
        alter table empyre.__island rename column name to moniker;
    end if;
end $$;

alter table empyre.__island add column if not exists location text;
alter table empyre.__island add column if not exists acres bigint;

-- empyre.island is built with i.*, so it keeps the columns it had at creation. Recreate it so it includes location and acres.
drop view if exists empyre.island;
create view empyre.island as
    select
        i.*,
        timezone(currentmember.tz, i.datediscovered) as datediscoveredlocal
    from empyre.__island as i
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

grant select on empyre.__island to term, web, sysop;
grant all on empyre.__island to term, sysop;
grant select on empyre.island to term, web, sysop;
