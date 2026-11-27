import argparse
import os
from pathlib import Path
from typing import Final

from objectselector import __version__, messages
from objectselector.cli.arguments import Command
from objectselector.paths import (
    DEFAULT_CACHE_DIRECTORY,
    DEFAULT_DATA_DIRECTORY,
    DEFAULT_INSTALL_DIRECTORY,
    DEFAULT_USER_DIRECTORY,
)

DEFAULT_WORKERS: Final = max(1, (os.cpu_count() or 2) - 1)
DEFAULT_PORT: Final = 8737


def add_location_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--user-directory", type=Path, default=DEFAULT_USER_DIRECTORY, help=messages.USER_DIRECTORY_HELP
    )
    parser.add_argument(
        "--install-directory", type=Path, default=DEFAULT_INSTALL_DIRECTORY, help=messages.INSTALL_DIRECTORY_HELP
    )
    parser.add_argument(
        "--cache-directory", type=Path, default=DEFAULT_CACHE_DIRECTORY, help=messages.CACHE_DIRECTORY_HELP
    )
    parser.add_argument(
        "--data-directory", type=Path, default=DEFAULT_DATA_DIRECTORY, help=messages.DATA_DIRECTORY_HELP
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="objectselector", description=messages.PROGRAM_DESCRIPTION)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    add_location_options(parser)
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser(Command.PATHS, help=messages.PATHS_HELP)
    add_export_parser(subparsers.add_parser(Command.EXPORT, help=messages.EXPORT_HELP))
    add_index_parser(subparsers.add_parser(Command.INDEX, help=messages.INDEX_HELP))
    subparsers.add_parser(Command.GROUP, help=messages.GROUP_HELP)
    serve = subparsers.add_parser(Command.SERVE, help=messages.SERVE_HELP)
    add_server_options(serve)
    serve.add_argument("--open", dest="open_browser", action="store_true", help=messages.SERVE_OPEN_HELP)
    start = subparsers.add_parser(Command.START, help=messages.START_HELP)
    add_index_parser(start)
    add_server_options(start)
    return parser


def add_server_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=messages.SERVE_PORT_HELP)
    parser.add_argument("--expose", action="store_true", help=messages.SERVE_EXPOSE_HELP)


def add_index_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help=messages.INDEX_WORKERS_HELP)


def add_export_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--template", type=Path, default=None, help=messages.EXPORT_TEMPLATE_HELP)
    parser.add_argument("--output", type=Path, required=True, help=messages.EXPORT_OUTPUT_HELP)
    parser.add_argument("--list", dest="object_list", type=Path, default=None, help=messages.EXPORT_LIST_HELP)
    parser.add_argument("--overwrite", action="store_true", help=messages.EXPORT_OVERWRITE_HELP)
    parser.add_argument("--research", action="store_true", help=messages.EXPORT_RESEARCH_HELP)
    parser.add_argument("--remove-unused", action="store_true", help=messages.EXPORT_REMOVE_UNUSED_HELP)
    parser.add_argument("--dry-run", action="store_true", help=messages.EXPORT_DRY_RUN_HELP)
    parser.add_argument("objects", type=Path, nargs="*", help=messages.EXPORT_OBJECTS_HELP)
