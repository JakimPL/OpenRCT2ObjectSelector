from pathlib import Path

from pydantic import BaseModel, ConfigDict

from objectselector.errors import GamePathMissingError
from objectselector.paths import CacheLayout, OpenRCT2Layout, RCT2Layout
from objectselector.settings.config_file import read_game_path


class Settings(BaseModel):
    """Every location the selector reads from or writes to."""

    model_config = ConfigDict(frozen=True)

    openrct2: OpenRCT2Layout
    rct2: RCT2Layout
    cache: CacheLayout


def discover_settings(*, user_directory: Path, install_directory: Path, cache_directory: Path) -> Settings:
    """Builds settings from the OpenRCT2 directories, taking the RCT2 location from OpenRCT2's own config."""
    openrct2 = OpenRCT2Layout(user_directory=user_directory, install_directory=install_directory)
    game_path = read_game_path(openrct2.config_file)
    if game_path is None:
        raise GamePathMissingError(openrct2.config_file)
    return Settings(
        openrct2=openrct2,
        rct2=RCT2Layout(game_directory=game_path),
        cache=CacheLayout(cache_directory=cache_directory),
    )
