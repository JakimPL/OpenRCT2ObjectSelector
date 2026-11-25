from pathlib import Path

from objectselector import messages


class SelectorError(Exception):
    """Base class for failures the command line reports to the user as a plain message."""


class GamePathMissingError(SelectorError):
    def __init__(self, config_file: Path) -> None:
        super().__init__(messages.GAME_PATH_MISSING.format(config_file=config_file))
