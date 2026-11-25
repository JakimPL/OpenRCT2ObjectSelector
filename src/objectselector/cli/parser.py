import argparse
from pathlib import Path

from objectselector import __version__, messages
from objectselector.cli.arguments import Command
from objectselector.paths import DEFAULT_CACHE_DIRECTORY, DEFAULT_INSTALL_DIRECTORY, DEFAULT_USER_DIRECTORY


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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="objectselector", description=messages.PROGRAM_DESCRIPTION)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    add_location_options(parser)
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser(Command.PATHS, help=messages.PATHS_HELP)
    return parser
