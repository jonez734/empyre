# import ttyio6 as ttyio
# import bbsengine6 as bbsengine

import argparse

from bbsengine6 import io

from . import lib


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return lib.buildargs(args, **kwargs)


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return True


# @since 20200803
# @see https://github.com/Pinacolada64/ImageBBS/blob/master/v1.2/games/empire6/plus_emp6_town.lbl#L90
def main(args: argparse.Namespace, **kwargs) -> bool | None:
    player = kwargs.get("player")
    io.echo(f"{{var:labelcolor}}current tax rate: {{var:labelcolor}}{player.taxrate}")
    x = io.inputinteger(
        "{var:promptcolor}tax rate: {var:inputcolor}", player.taxrate, **kwargs
    )
    io.echo("{/all}")
    if x is None or x < 1:
        io.echo("no change")
        return True
    if x > 50:
        io.echo(
            "King George looks at you sternly for trying to set such an exhorbitant tax rate, and vetoes the change.",
            level="error",
        )
        return True

    player.taxrate = x
    return True
