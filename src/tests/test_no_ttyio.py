"""empyre uses bbsengine6.io only. No module may import or reference the retired ttyio packages.

Comments are checked too, so retired references do not come back as copy-paste dead code.
"""

import pathlib
import re

SRC = pathlib.Path(__file__).resolve().parents[1] / "empyre"
PATTERN = re.compile(r"\bttyio\d*\b")


def test_no_module_references_ttyio():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if PATTERN.search(line):
                offenders.append(f"{path.relative_to(SRC)}:{lineno}: {line.strip()}")
    assert offenders == [], "ttyio must not be used in empyre:\n" + "\n".join(offenders)
