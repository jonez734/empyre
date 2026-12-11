"""Rehearsal only: run the real `empyre --install` path against zoid6test, bypassing only the superuser gate.

The gate refuses any role that is not a superuser, so a non-superuser rehearsal patches checksuperuser. Nothing else is
patched: every install step runs for real. Never point this at zoid6.
"""

import argparse
import getpass
import sys
from unittest.mock import patch

from bbsengine6 import database
from empyre import __main__ as em


def main() -> int:
    p = argparse.ArgumentParser()
    database.buildargdatabasegroup(p, {
        "databasename": "zoid6test", "databasehost": "/var/run/postgresql", "databaseport": 5432,
        "databaseuser": getpass.getuser(), "databasepassword": None,
    })
    args = p.parse_args(["--databasename=zoid6test"])
    args.debug = False
    with patch("empyre.__main__.checksuperuser.main", return_value=True):
        rc = em.run_install(args)
    print("RC", rc, flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
