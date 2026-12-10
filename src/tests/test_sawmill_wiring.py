"""How the sawmill runs (handbook/todo/sawmill.md, step 8).

For this stage produce() is a direct call: no turn process runs it. The only menu entry is a sysop action that runs one batch,
and a non-sysop is refused before anything is read or written.
"""

from unittest.mock import MagicMock, patch

from empyre import sawmill


def test_a_sysop_runs_one_batch_from_the_menu():
    with patch("empyre.sawmill.produce", return_value={"success": True, "message": "ok"}) as produce:
        result = sawmill.sysop_batch(MagicMock(), "sawmill_mainland_1", sysop=True, pool=None)
    assert result["success"] is True
    produce.assert_called_once()


def test_a_non_sysop_is_refused_and_nothing_is_run():
    with patch("empyre.sawmill.produce") as produce:
        result = sawmill.sysop_batch(MagicMock(), "sawmill_mainland_1", sysop=False, pool=None)
    assert result["success"] is False
    produce.assert_not_called()


def test_no_turn_process_runs_the_sawmill():
    """The turn code must not call produce: production is a sysop action until a turn process is decided."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "empyre"
    callers = [f.name for f in root.rglob("*.py")
               if "sawmill.produce" in f.read_text(encoding="utf-8") and f.name not in ("sawmill.py", "test_sawmill_wiring.py")]
    assert callers == []
