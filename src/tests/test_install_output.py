"""The result of --install and --startup must still be on screen after the bottom bar shuts down.

bottombar.shutdown() clears the bar's line in the finally block, which can erase the last message on a short
terminal. The final result is printed after shutdown, so it survives.
"""

from unittest.mock import MagicMock, patch

from empyre import __main__ as em


def _run_main(argv, code):
    import sys

    order = []
    with patch.object(sys, "argv", argv), \
            patch.object(em.libempyre, "buildargs") as buildargs, \
            patch.object(em.bottombar, "init"), \
            patch.object(em.bottombar, "shutdown", side_effect=lambda: order.append("shutdown")), \
            patch.object(em.libempyre, "init"), \
            patch.object(em, "run_install", side_effect=lambda a: order.append("install") or code), \
            patch.object(em, "run_startup_check", side_effect=lambda a: order.append("startup") or code), \
            patch.object(em, "main_exit_code", side_effect=lambda a: order.append("game") or code):
        buildargs.return_value.parse_args.return_value = em.libempyre.buildargs().parse_args(argv[1:])
        try:
            em.main()
        except SystemExit as exc:
            return exc.code, order
    return None, order


def test_the_result_is_reported_after_the_bar_shuts_down():
    code, order = _run_main(["empyre", "--install", "--databasename", "zoid6"], 0)
    assert order == ["install", "shutdown"]
    assert code == 0


def test_a_failed_install_exits_nonzero_after_the_bar_shuts_down():
    code, order = _run_main(["empyre", "--install", "--databasename", "zoid6"], 1)
    assert code == 1
    assert order == ["install", "shutdown"]


def test_the_outcome_line_is_written_after_shutdown():
    """The outcome line must come from main(), after the bar is shut down, so the bar cannot erase it."""
    import sys

    order = []
    with patch.object(sys, "argv", ["empyre", "--install", "--databasename", "zoid6"]), \
            patch.object(em.bottombar, "init"), \
            patch.object(em.bottombar, "shutdown", side_effect=lambda: order.append("shutdown")), \
            patch.object(em.libempyre, "init"), \
            patch.object(em, "run_install", side_effect=lambda a: order.append("install") or 0), \
            patch.object(em.io, "echo", side_effect=lambda *a, **k: order.append("echo:" + str(a[0])[:30])):
        try:
            em.main()
        except SystemExit:
            pass
    outcome = [o for o in order if o.startswith("echo:")]
    assert outcome, order
    assert order.index(outcome[-1]) > order.index("shutdown"), order
