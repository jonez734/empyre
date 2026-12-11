"""Read-only: report bbsengine6 stage_zero's access check for the role this runs as, against a database.

Run it as the role that runs `bed --install` (jam). Prints ACCESS True or False. It writes nothing.
"""

import argparse
import getpass
import sys

from bbsengine6 import database
from bbsengine6.backend import stage_zero


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--debug", action="store_true", default=False)
    database.buildargdatabasegroup(p, {
        "databasename": "zoid6", "databasehost": "/var/run/postgresql", "databaseport": 5432,
        "databaseuser": getpass.getuser(), "databasepassword": None,
    })
    args = p.parse_args(["--databasename=zoid6"])
    with database.connect(args) as conn:
        result = stage_zero.access(args, "run", conn=conn)
    print("ACCESS", result, "as", getpass.getuser(), flush=True)
    return 0 if result is True else 1


if __name__ == "__main__":
    sys.exit(main())
