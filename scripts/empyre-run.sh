#!/bin/sh
# Run empyre from this checkout: the repo's .venv for third-party packages, with the sibling bbsengine6 and bed sources
# on PYTHONPATH. Use for --install, --startup, and tests. Nothing here lives in /tmp.
#
#   scripts/empyre-run.sh --startup --databasename zoid6 --bed-disable
set -eu
here="$(cd "$(dirname "$0")/.." && pwd)"
work="$(cd "$here/.." && pwd)"
PYTHONPATH="$here/src:$work/bbsengine6/py/src:$work/bed/src:$work/zoid6/src${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONPATH
exec "$here/.venv/bin/python" -m empyre "$@"
