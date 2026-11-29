"""Copy quest narrative text from archive/empire6 into src/empyre/quests/<quest>/ as markdown.

Only the archive's terminal controls are removed: the '<Press any Key>' line and the '\\g1' page marker. The story
text is copied as written. Each output file must be non-empty.

Usage: python scripts/quest-text-from-archive.py
"""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "archive" / "empire6"
QUESTS = ROOT / "src" / "empyre" / "quests"

# (folder, file, archive source, description of what it is)
MAP = [
    ("rescuemaidensister", "description.md", "win3.txt"),
    ("rescuemaidensister", "success.md", "win3.txt"),
    ("questofgods", "description.md", "win4.txt"),
    ("questofgods", "success.md", "win4.txt"),
    ("evilcult", "description.md", "win5.txt"),
    ("evilcult", "success.md", "win5.txt"),
    ("islandofspice", "description.md", "win6.txt"),
    ("islandofspice", "success.md", "win6.txt"),
    ("birdcity", "description.md", "win7.txt"),
    ("birdcity", "success.md", "win7.txt"),
    ("mountainsideship", "description.md", "win8.txt"),
    ("mountainsideship", "success.md", "win8.txt"),
    ("raidpiratecamp", "success.md", "win1.txt"),
    ("hauntedcave", "success.md", "win2.txt"),
    ("zircon", "description.md", "zircon-intro.txt"),
    ("zircon", "fail.md", "zircon-lose.txt"),
]

CONTROL_PREFIXES = ("<Press any Key>", "\\g")


def clean(text: str) -> str:
    kept = [line for line in text.splitlines() if not line.lstrip().startswith(CONTROL_PREFIXES)]
    body = "\n".join(line.rstrip() for line in kept).strip()
    return body + "\n"


def first_paragraph(text: str) -> str:
    """The setup, without the outcome: the description must not reveal the reward."""
    return text.strip().split("\n\n", 1)[0] + "\n"


def main() -> int:
    for folder, name, source in MAP:
        raw = (ARCHIVE / source).read_text(encoding="latin-1")
        body = clean(raw)
        if not body.strip():
            print(f"empty after cleaning: {source}", file=sys.stderr)
            return 1
        if name == "description.md" and source.startswith("win"):
            body = first_paragraph(body)
        target = QUESTS / folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
        print(f"wrote {target.relative_to(ROOT)} from {source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
