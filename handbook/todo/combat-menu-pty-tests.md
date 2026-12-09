# Fix nine failing combat menu pty tests

Status: open. These nine tests in `src/tests/test_combat_menu_pty.py` fail on a clean HEAD worktree, so they predate the
shop work. They are not caused by the office, owner or stock changes.

Failing tests:
- `test_combat_menu_lists_the_five_attacks`
- `test_q_ceases_fighting`
- `test_six_also_ceases_fighting`
- `test_each_attack_key_runs_its_module` (5 cases: 1 to 5)
- `test_question_mark_shows_the_help_again`

Observed errors:
- The first failure reads `Attack Whom? >>` where the test expects the menu, so the screen state is not what the test
  reaches.
- Some runs report `remaining connection slots are reserved for role` on `zoid6test`, so they can also be affected by
  load on the server.

- [ ] Reproduce on a clean worktree of HEAD, one test at a time, to separate timing from logic.
- [ ] Check whether the pty reads wait for the prompt or read a fixed amount of output.
- [ ] Fix the wait or the expected screen so the test waits for the state it asserts.
- [ ] Confirm the tests pass alone and in the full suite, and pass on a repeat run.
- [ ] Confirm the test still fails when the menu behaviour is broken (mutation check).
