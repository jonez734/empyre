"""Every empyre table the install writes to must be created by the install's class list (startup CLASSES).

A table that is written at install but missing from CLASSES only exists where someone created it by hand, so a fresh
install fails. This test reads the install's SQL-writing code and checks each table is in CLASSES.
"""

import importlib
import re
from pathlib import Path

startup = importlib.import_module("empyre.startup.main")

SRC = Path(__file__).resolve().parents[1] / "empyre"


def classes():
    return {cls for cls, _ in startup.CLASSES}


def test_the_shop_stock_table_is_created_by_bbsengine6_not_the_install():
    assert "empyre.__shop_storage" not in classes()
    from bbsengine6.backend import checkbank
    assert "shop.__shop_storage" in {c for c, _ in checkbank.BANK_CLASSES}


def test_every_table_written_at_install_is_in_the_class_list():
    written = set()
    for path in (SRC / "bank_install.py", SRC / "identity.py", SRC / "__main__.py"):
        text = path.read_text(encoding="utf-8")
        written |= {f"empyre.{m}" for m in re.findall(r"insert into empyre\.(\w+)", text)}
    missing = {t for t in written if t not in classes()}
    assert not missing, f"written at install but not created by it: {sorted(missing)}"
