import argparse

from .. import lib as empyre


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    """Register the town menu's arguments on the subcommand parser, if one was given."""
    subparser = kwargs.get("subparser")
    if subparser is not None:
        subparser.add_argument(
            "--choice",
            type=str,
            default=None,
            help="Town menu hotkey (C/L/P/R/T/E/Y) to auto-select",
        )
    return None


def runmodule(args: argparse.Namespace, modulename: str, **kwargs) -> bool | None:
    return empyre.runmodule(args, f"town.{modulename}", **kwargs)


def checkmodule(args: argparse.Namespace, modulename: str, **kwargs) -> bool:
    return empyre.checkmodule(args, f"town.{modulename}", **kwargs)
