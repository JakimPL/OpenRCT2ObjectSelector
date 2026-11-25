import sys
from collections.abc import Sequence

from objectselector.cli.arguments import Arguments, Command, settings_from
from objectselector.cli.parser import build_parser
from objectselector.cli.paths_command import run_paths
from objectselector.errors import SelectorError


def dispatch(arguments: Arguments) -> int:
    match arguments.command:
        case None:
            build_parser().print_help()
            return 0
        case Command.PATHS:
            return run_paths(settings_from(arguments))


def main(arguments: Sequence[str] | None = None) -> int:
    parsed = build_parser().parse_args(arguments, namespace=Arguments())
    try:
        return dispatch(parsed)
    except SelectorError as error:
        print(error, file=sys.stderr)
        return 1
