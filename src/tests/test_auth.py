"""empyre signs the member in through bed, as casino does, and sets that member for the run.

bed's shared prompt and login are mocked. These tests pin: success sets the member and returns it; a refusal returns
None and sets nothing; bed unreachable prints bed_unavailable and returns None; the bed arguments come from empyre's
--bed-* flags.
"""

import argparse
from unittest.mock import patch

import pytest

from empyre import auth


def _args(**over):
    base = dict(bed_host="localhost", bed_port=8765, bed_path="/", bed_call_timeout=5.0,
                bed_probe_timeout=0.25, debug=False, databasename="zoid6test")
    base.update(over)
    return argparse.Namespace(**base)


@pytest.fixture(autouse=True)
def _clean_member_cache():
    from bbsengine6.member import lib as member_lib
    member_lib.clear_current_moniker_cache()
    yield
    member_lib.clear_current_moniker_cache()


def test_success_sets_the_member_for_the_run_and_returns_it():
    from bbsengine6.member import lib as member_lib

    with patch("empyre.auth._bed_authenticate", return_value=("ok", "tok", "alice")) as bed:
        moniker = auth.authenticate(_args())
    assert moniker == "alice"
    assert member_lib.getcurrentmoniker(object()) == "alice"
    bed.assert_called_once()


def test_a_refusal_prints_the_bed_status_code_and_returns_none():
    from bbsengine6.member import lib as member_lib

    with patch("empyre.auth._bed_authenticate", return_value=("bad_credentials", "", "alice")), \
            patch("empyre.auth.io.echo") as echo:
        assert auth.authenticate(_args()) is None
    assert not hasattr(member_lib._threadlocal, "moniker")
    assert any("sign-in refused" in c.args[0] and "bad_credentials" in c.args[0] for c in echo.call_args_list)


def test_a_refusal_with_a_different_code_names_that_code():
    with patch("empyre.auth._bed_authenticate", return_value=("database_error", "", "alice")), \
            patch("empyre.auth.io.echo") as echo:
        assert auth.authenticate(_args()) is None
    assert any("database_error" in c.args[0] for c in echo.call_args_list)


def test_bed_unreachable_prints_bed_unavailable_not_sign_in_refused():
    from bed.client.exceptions import BedUnavailable

    with patch("empyre.auth._bed_authenticate", side_effect=BedUnavailable("refused")), \
            patch("empyre.auth.io.echo") as echo:
        assert auth.authenticate(_args()) is None
    messages = [c.args[0] for c in echo.call_args_list]
    assert any("bed unavailable" in m for m in messages)
    assert not any("sign-in refused" in m for m in messages)


def test_bed_arguments_come_from_empyre_bed_flags():
    args = _args(bed_host="bed.example", bed_port=9000, bed_path="/ws")
    bed_args = auth._bed_auth_args(args)
    assert (bed_args.bed_host, bed_args.bed_port, bed_args.bed_path) == ("bed.example", 9000, "/ws")
