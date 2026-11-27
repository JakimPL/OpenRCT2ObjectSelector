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
from objectselector.cli.start_command import run_start_command
from objectselector.errors import SelectorError
from objectselector.settings.model import Settings

LOG_FORMAT: Final = "%(message)s"


def dispatch(arguments: Arguments) -> int:
    if arguments.command is None:
        build_parser().print_help()
        return 0
    return run_command(arguments.command, settings_from(arguments), arguments)


def run_command(command: Command, settings: Settings, arguments: Arguments) -> int:
    match command:
        case Command.PATHS:
            return run_paths(settings)
        case Command.EXPORT:
            return run_export(settings, arguments)
        case Command.GROUP:
            return run_group_command(settings, only_when_changed=False)
        case Command.SERVE:
            return run_serve_command(
                settings, port=arguments.port, expose=arguments.expose, open_browser=arguments.open_browser
            )
        case Command.START:
            return run_start_command(settings, workers=arguments.workers, port=arguments.port, expose=arguments.expose)
        case Command.INDEX:
            return run_index_command(settings, workers=arguments.workers)


def main(arguments: Sequence[str] | None = None) -> int:
    parsed = build_parser().parse_args(arguments, namespace=Arguments())
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    try:
        return dispatch(parsed)
    except SelectorError as error:
        print(error, file=sys.stderr)
        return 1
