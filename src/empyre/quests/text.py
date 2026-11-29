"""Quest text: each quest folder holds description.md, success.md and fail.md.

open_part() returns an open file object for one part of one quest, or None when that part is not there. It is the
form util.filedisplay takes, as instructions.py passes its packaged file. read() returns the same text as a string.
Parts are the three names below and nothing else; there is no fallback to the old empyre/data text files.
"""

import importlib
import importlib.resources as resources

PARTS = ("description", "success", "fail")


def _check(part: str) -> None:
    if part not in PARTS:
        raise ValueError(f"unknown quest text part: {part!r}")


def _resource(quest: str, part: str):
    try:
        package = importlib.import_module(f"empyre.quests.{quest}")
    except ModuleNotFoundError:
        return None
    node = resources.files(package).joinpath(f"{part}.md")
    return node if node.is_file() else None


def open_part(quest: str, part: str):
    """An open text file for the part, or None. The caller closes it (or uses it as a context manager)."""
    _check(part)
    node = _resource(quest, part)
    return node.open("r", encoding="utf-8") if node is not None else None


def read(quest: str, part: str) -> str | None:
    """The part's text, or None when that part is not there."""
    _check(part)
    node = _resource(quest, part)
    return node.read_text(encoding="utf-8") if node is not None else None
