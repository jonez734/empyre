# Member runtime role: who runs empyre and casino queries for a bed-signed-in member (decision needed)

Status: open. Found by read-only checks on live zoid6 (2026-11).

## What the checks showed

- Bed runs a session's requests as `SET LOCAL ROLE <role_for_session>`. `role_for_session` returns the bare
  moniker (`bed/src/bed/main.py:1469`). For `alice` that is the role `alice`, which does not exist.
- `bbsengine6/pgrole.py` provisions a per-member role `m_<moniker>` (`ensure_login_role`) and records it in
  `engine.pgrole`. Nothing in bed calls it, so no code provisions a role for a new member.
- `engine.pgrole` maps `jam` to `jam`, and `lo_test`, `opencode` to `m_lo_test`, `m_opencode`. `alice` has no row.
- Grants on live zoid6 (`has_table_privilege`):

  | role | login | empyre.__player insert | empyre.player select | casino.__player insert | casino.__bank_player insert |
  |---|---|---|---|---|---|
  | jam | yes (superuser) | yes | yes | yes | yes |
  | bed_zoid6 | yes | no | no | yes | no |
  | m_lo_test | no | no | no | no | no |
  | m_opencode | no | no | no | yes | yes |

## Consequence

A member signed in through bed cannot run empyre's new-player insert, and cannot run casino's bank insert, under
the role bed chooses for the session. The game path therefore needs a decision before the new-player code is written.

## Options (decide first)

1. Provision `m_<moniker>` for each member at sign-in (`ensure_login_role`), and grant the game tables to a
   member group. Bed's session role then works as designed.
2. Keep one game role for all members (for example `bed_zoid6`) and grant it the empyre and casino tables it
   needs. Simpler; the member is identified by the authenticated moniker in the application, not by the role.
3. Run the game as the login user (`jam`) only. Not suitable for members.

Recommendation: option 2 for now, with the grants written in SQL in the owning project, and option 1 later if
per-member database privileges are needed.

## Steps once decided

- [ ] Choose the option above, and write the grant SQL in the owning project (empyre `sql/`, casino `sql/`).
- [ ] Test the grants on `zoid6test` first, then apply to live `zoid6` as a superuser.
- [ ] Only then write the empyre new-player code against that role.

## Build attempt (option 1), 2026-11

- `ensure_login_role` (bbsengine6) creates `m_<moniker>` as NOLOGIN, grants `member`, and grants `USAGE` on
  `engine`. It does not grant the empyre or casino game tables.
- `member` is a NOLOGIN group with 3723 members on `zoid6test`. It has no empyre grants today.
- Granting the empyre and casino game tables to `member` would reach every member at once. That is a
  permissions change to approve, not a routine step, so it was not applied.
- Next: decide whether option 1 means granting the game tables to `member` (broad), or a narrower group that
  only provisioned game members join.

## Applied on live zoid6 (2026-11)

- `empyre_member` and `casino_member` exist, with the grants from `empyre_member_role.sql` and
  `casino_member_role.sql`. Verified: each can write its own game tables, and neither can write the other's.
- Member of each game role on live zoid6: `opencode` only (from the grant setup). `alice` is not provisioned:
  no database role, no `engine.pgrole` row.
- Next: add the game-role membership to provisioning (`ensure_login_role` path in the console), so a provisioned
  member joins `empyre_member` / `casino_member`, then provision `alice` through the console.
- Known, not changed: zoid6 has a glibc collation version mismatch (2.42 in the database, 2.44 on the OS). Needs
  an index rebuild and REFRESH COLLATION VERSION; a data-structure change, so it needs approval.
