import logging
import sys
from collections.abc import Sequence
from typing import Final

from objectselector.cli.arguments import Arguments, Command, settings_from
from objectselector.cli.export_command import run_export
from objectselector.cli.group_command import run_group_command
from objectselector.cli.index_command import run_index_command
from objectselector.cli.parser import build_parser
from objectselector.cli.paths_command import run_paths
from objectselector.cli.serve_command import run_serve_command
from objectselector.errors import SelectorError

LOG_FORMAT: Final = "%(message)s"


def dispatch(arguments: Arguments) -> int:
    match arguments.command:
        case None:
            build_parser().print_help()
            return 0
        case Command.PATHS:
            return run_paths(settings_from(arguments))
        case Command.EXPORT:
            return run_export(settings_from(arguments), arguments)
        case Command.GROUP:
            return run_group_command(settings_from(arguments))
        case Command.SERVE:
            return run_serve_command(settings_from(arguments), port=arguments.port, expose=arguments.expose)
        case Command.INDEX:
            return run_index_command(settings_from(arguments), workers=arguments.workers)


def main(arguments: Sequence[str] | None = None) -> int:
    parsed = build_parser().parse_args(arguments, namespace=Arguments())
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    try:
        return dispatch(parsed)
    except SelectorError as error:
        print(error, file=sys.stderr)
        return 1
