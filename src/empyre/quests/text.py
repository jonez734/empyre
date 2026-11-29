"""Quest text: each quest folder holds description.md, success.md and fail.md.

open_part() returns an open file object for one part of one quest, or None when that part is not there. It is the
form util.filedisplay takes, as instructions.py passes its packaged file. read() returns the same text as a string.
Parts are the three names below and nothing else; there is no fallback to the old empyre/data text files.
"""

import contextlib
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


@contextlib.contextmanager
def path_part(quest: str, part: str):
    """Yield a real filesystem path for one part of one quest, or None when it is absent.

    io.echo_file takes a path. importlib.resources.as_file gives one even when the package is inside a zip, extracting
    it for the duration of the block.
    """
    _check(part)
    node = _resource(quest, part)
    if node is None:
        yield None
        return
    with resources.as_file(node) as path:
        yield path
