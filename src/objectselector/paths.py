import os
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict

DEFAULT_USER_DIRECTORY: Final = Path.home() / "Documents" / "OpenRCT2"
DEFAULT_INSTALL_DIRECTORY: Final = Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "OpenRCT2"
DEFAULT_CACHE_DIRECTORY: Final = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache")) / "objectselector"
DEFAULT_DATA_DIRECTORY: Final = Path(os.environ.get("APPDATA", Path.home() / ".local" / "share")) / "objectselector"

PACKAGE_DIRECTORY: Final = Path(__file__).resolve().parent
WEB_BUILD_DIRECTORY: Final = PACKAGE_DIRECTORY / "server" / "static"
DEFAULT_TEMPLATE_NAME: Final = "Empty.park"
PARK_SUFFIX: Final = ".park"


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
    def generated_object_directory(self) -> Path:
        """Where the objects made for themes and palettes of yours are installed, so the game loads them."""
        return self.object_directory / "objectselector"

    @property
    def landscape_directory(self) -> Path:
        return self.user_directory / "landscape"

    @property
    def default_template(self) -> Path:
        return self.landscape_directory / DEFAULT_TEMPLATE_NAME

    def landscape_path(self, output: Path) -> Path:
        """Places a bare file name in the landscape folder and gives it the park extension."""
        path = output if output.parent != Path(".") else self.landscape_directory / output
        return path if path.suffix.lower() == PARK_SUFFIX else path.with_name(path.name + PARK_SUFFIX)

    @property
    def save_directory(self) -> Path:
        return self.user_directory / "save"

    @property
    def scenario_directory(self) -> Path:
        return self.user_directory / "scenario"

    @property
    def quarantine_directory(self) -> Path:
        return self.user_directory / "object_quarantine"

    @property
    def vanilla_object_directory(self) -> Path:
        return self.install_directory / "data" / "object"

    @property
    def fonts_file(self) -> Path:
        return self.install_directory / "data" / "fonts.dat"

    @property
    def palettes_file(self) -> Path:
        """The game's palette file, which also holds the color maps of every ride and scenery color."""
        return self.install_directory / "data" / "palettes.dat"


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


class RCT1Layout(BaseModel):
    """File layout of an original RollerCoaster Tycoon installation, used for its CSG scenery images."""

    model_config = ConfigDict(frozen=True)

    game_directory: Path

    @property
    def csg_index_candidates(self) -> tuple[Path, ...]:
        return (
            self.game_directory / "Data" / "CSG1I.DAT",
            self.game_directory / "RCTdeluxe_install" / "Data" / "CSG1I.DAT",
        )

    @property
    def csg_data_candidates(self) -> tuple[Path, ...]:
        return (self.game_directory / "Data" / "CSG1.DAT", self.game_directory / "Data" / "CSG1.1")

    @property
    def csg_files(self) -> tuple[Path, Path] | None:
        """The CSG header and data files, or ``None`` when either is missing."""
        index_file = next((path for path in self.csg_index_candidates if path.is_file()), None)
        data_file = next((path for path in self.csg_data_candidates if path.is_file()), None)
        if index_file is None or data_file is None:
            return None
        return index_file, data_file


class DataLayout(BaseModel):
    """Files that hold the user's own work, kept apart from the cache so a rebuild never loses them."""

    model_config = ConfigDict(frozen=True)

    data_directory: Path

    @property
    def selections_file(self) -> Path:
        return self.data_directory / "selections.sqlite"

    @property
    def library_file(self) -> Path:
        return self.data_directory / "library.sqlite"

    @property
    def custom_themes_file(self) -> Path:
        return self.data_directory / "custom_themes.sqlite"

    @property
    def custom_palettes_file(self) -> Path:
        return self.data_directory / "custom_palettes.sqlite"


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
