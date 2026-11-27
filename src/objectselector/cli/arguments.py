import argparse
from enum import StrEnum
from pathlib import Path

from objectselector.settings.model import Settings, discover_settings


class Command(StrEnum):
    PATHS = "paths"
    EXPORT = "export"
    INDEX = "index"
    GROUP = "group"
    SERVE = "serve"
    START = "start"


class Arguments(argparse.Namespace):
    command: Command | None
    user_directory: Path
    install_directory: Path
    cache_directory: Path
    data_directory: Path
    template: Path | None
    output: Path
    object_list: Path | None
    objects: list[Path]
    overwrite: bool
    research: bool
    remove_unused: bool
    dry_run: bool
    workers: int
    port: int
    expose: bool
    open_browser: bool


def settings_from(arguments: Arguments) -> Settings:
    return discover_settings(
        user_directory=arguments.user_directory,
        install_directory=arguments.install_directory,
        cache_directory=arguments.cache_directory,
        data_directory=arguments.data_directory,
    )
