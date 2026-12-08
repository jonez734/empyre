# Attacks-per-day: exemptions (deferred)

Status: deferred by the user ("not for now").

The attacks-per-day throttle (`attacks-per-day.md`) applies to every player, including bot
accounts. A sysop exemption for bots has not been decided.

- [ ] Decide whether any account (for example, a bot or a sysop test account) is exempt from the limit.
- [ ] If yes, decide how the exemption is recorded: a member flag, a config list of monikers, or a role.
- [ ] If yes, add the exemption check to `attack_allowed` in `combat/main.py`, with tests.
- [ ] Confirm the exemption cannot be granted by a player, only by a sysop.
