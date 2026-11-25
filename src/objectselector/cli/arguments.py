import argparse
from enum import StrEnum
from pathlib import Path

from objectselector.settings.model import Settings, discover_settings


class Command(StrEnum):
    PATHS = "paths"
    EXPORT = "export"
    INDEX = "index"
    GROUP = "group"


class Arguments(argparse.Namespace):
    command: Command | None
    user_directory: Path
    install_directory: Path
    cache_directory: Path
    template: Path | None
    output: Path
    object_list: Path | None
    objects: list[Path]
    overwrite: bool
    workers: int


def settings_from(arguments: Arguments) -> Settings:
    return discover_settings(
        user_directory=arguments.user_directory,
        install_directory=arguments.install_directory,
        cache_directory=arguments.cache_directory,
    )
