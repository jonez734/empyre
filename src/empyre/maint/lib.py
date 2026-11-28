import argparse

from .. import lib as libempyre


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    """The maintenance package adds no arguments of its own. Returns None, as the skeleton's buildargs does."""
    return None


def runmodule(args, modulename, **kwargs):
    return libempyre.runmodule(args, f"maint.{modulename}", **kwargs)
