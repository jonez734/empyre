"""Quest text: each quest folder holds description.md, success.md and fail.md.

read() returns the text for one part of one quest, or None when that part is not there. Parts are the three names
below and nothing else; there is no fallback to the old empyre/data text files.
"""

import importlib
import importlib.resources as resources

PARTS = ("description", "success", "fail")


def read(quest: str, part: str) -> str | None:
    if part not in PARTS:
        raise ValueError(f"unknown quest text part: {part!r}")
    try:
        package = importlib.import_module(f"empyre.quests.{quest}")
    except ModuleNotFoundError:
        return None
    filename = f"{part}.md"
    if not resources.files(package).joinpath(filename).is_file():
        return None
    return resources.files(package).joinpath(filename).read_text(encoding="utf-8")
