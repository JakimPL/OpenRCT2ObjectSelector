import os
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict

DEFAULT_USER_DIRECTORY: Final = Path.home() / "Documents" / "OpenRCT2"
DEFAULT_INSTALL_DIRECTORY: Final = Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "OpenRCT2"
DEFAULT_CACHE_DIRECTORY: Final = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache")) / "objectselector"

PACKAGE_DIRECTORY: Final = Path(__file__).resolve().parent
WEB_BUILD_DIRECTORY: Final = PACKAGE_DIRECTORY / "server" / "static"


class OpenRCT2Layout(BaseModel):
    """File layout of an OpenRCT2 installation together with its user data directory."""

    model_config = ConfigDict(frozen=True)

    user_directory: Path
    install_directory: Path

    @property
    def config_file(self) -> Path:
        return self.user_directory / "config.ini"

    @property
    def object_directory(self) -> Path:
        return self.user_directory / "object"

    @property
    def landscape_directory(self) -> Path:
        return self.user_directory / "landscape"

    @property
    def quarantine_directory(self) -> Path:
        return self.user_directory / "object_quarantine"

    @property
    def vanilla_object_directory(self) -> Path:
        return self.install_directory / "data" / "object"


class RCT2Layout(BaseModel):
    """File layout of an original RollerCoaster Tycoon 2 installation."""

    model_config = ConfigDict(frozen=True)

    game_directory: Path

    @property
    def object_data_directory(self) -> Path:
        return self.game_directory / "ObjData"

    @property
    def graphics_file(self) -> Path:
        return self.game_directory / "Data" / "g1.dat"


class CacheLayout(BaseModel):
    """Files the selector keeps between runs: the catalog database and rendered thumbnails."""

    model_config = ConfigDict(frozen=True)

    cache_directory: Path

    @property
    def catalog_file(self) -> Path:
        return self.cache_directory / "catalog.sqlite"

    @property
    def thumbnail_directory(self) -> Path:
        return self.cache_directory / "thumbnails"
