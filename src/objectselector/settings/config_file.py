import configparser
from pathlib import Path
from typing import Final

GENERAL_SECTION: Final = "general"
GAME_PATH_KEY: Final = "game_path"


def unquote_value(raw_value: str) -> str:
    """Turns an OpenRCT2 config value such as ``"D:\\Games"`` into the plain string it stores."""
    stripped = raw_value.strip()
    if len(stripped) >= 2 and stripped.startswith('"') and stripped.endswith('"'):
        stripped = stripped[1:-1]
    return stripped.replace("\\\\", "\\").replace('\\"', '"')


def read_general_value(config_file: Path, key: str) -> str | None:
    """Reads one key from the ``[general]`` section of OpenRCT2's ``config.ini``."""
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(config_file, encoding="utf-8")
    if not parser.has_option(GENERAL_SECTION, key):
        return None
    return unquote_value(parser.get(GENERAL_SECTION, key))


def read_game_path(config_file: Path) -> Path | None:
    """Returns the RCT2 directory OpenRCT2 was set up with."""
    value = read_general_value(config_file, GAME_PATH_KEY)
    if not value:
        return None
    return Path(value)
