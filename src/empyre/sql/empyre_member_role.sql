-- empyre_member: the group role a provisioned empyre player belongs to. NOLOGIN; members join it at provisioning.
-- Grants only what a playing member needs on empyre's tables. No bank access (that is casino's).
-- Idempotent: safe to re-run. Run as a superuser (or the owner of the empyre schema).

do $role$
begin
    if not exists (select 1 from pg_roles where rolname = 'empyre_member') then
        create role empyre_member nologin;
    end if;
end
$role$;

grant usage on schema empyre to empyre_member;
grant select, insert, update, delete on empyre.__player, empyre.__island, empyre.__ship,
    empyre.__colony, empyre.__newsentry to empyre_member;
grant select on empyre.player, empyre.island, empyre.ship, empyre.colony, empyre.newsentry to empyre_member;
