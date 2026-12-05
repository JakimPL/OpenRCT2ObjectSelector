import threading
from pathlib import Path
from typing import Final, Protocol

from objectselector.browse.view import CatalogView, CustomThemeEntry
from objectselector.custom_themes.group_object import group_file
from objectselector.custom_themes.keys import group_identifier
from objectselector.graphics.sprite import Sprite

PARK_OBJECT_SUFFIX: Final = ".parkobj"
PARTIAL_SUFFIX: Final = ".partial"


class IconPictures(Protocol):
    """Finds the picture an object file shows first, for the tab of a theme of yours."""

    def picture(self, path: str) -> Sprite | None: ...


class TabInstaller:
    """Writes the scenery groups of themes of yours into OpenRCT2's object folder, so they show as tabs in the game.

    Each theme has one file named after its token, which stays the same through renames; a theme taken over from a
    file found in the object folder keeps that file, so the game sees one object per theme. A file is rewritten
    when its contents change, as a whole, by replacing the old file in one step. Installs run one at a time, as
    several pages may export at once. Files of deleted themes stay, since parks exported earlier load them.
    """

    def __init__(self, directory: Path, pictures: IconPictures) -> None:
        self.directory = directory
        self.pictures = pictures
        self.lock = threading.Lock()

    def path(self, theme: CustomThemeEntry, view: CatalogView) -> Path:
        """The file the theme's group is in: the one the catalog found for it, or a new one in ``directory``."""
        found = next(
            (
                group.object.path
                for group in view.exported.themes.values()
                if group.exported_theme is not None and group.exported_theme.token == theme.token
            ),
            None,
        )
        return (
            Path(found)
            if found is not None
            else self.directory / f"{group_identifier(theme.token)}{PARK_OBJECT_SUFFIX}"
        )

    def contents(self, theme: CustomThemeEntry, view: CatalogView) -> bytes:
        picture = self.pictures.picture(theme.icon_path) if theme.icon_path is not None else None
        return group_file(theme, view, picture)

    def changed(self, themes: list[CustomThemeEntry], view: CatalogView) -> list[tuple[CustomThemeEntry, bytes]]:
        """The themes with members whose installed file is missing or out of date, with their new contents."""
        result: list[tuple[CustomThemeEntry, bytes]] = []
        for theme in themes:
            if not theme.members:
                continue
            contents = self.contents(theme, view)
            path = self.path(theme, view)
            if not path.is_file() or path.read_bytes() != contents:
                result.append((theme, contents))
        return result

    def pending(self, themes: list[CustomThemeEntry], view: CatalogView) -> list[str]:
        """Names of the themes an install would write."""
        return [theme.name for theme, _ in self.changed(themes, view)]

    def install(self, themes: list[CustomThemeEntry], view: CatalogView) -> list[str]:
        """Writes the files that are missing or out of date; returns the names of the themes written."""
        with self.lock:
            written = self.changed(themes, view)
            for theme, contents in written:
                path = self.path(theme, view)
                path.parent.mkdir(parents=True, exist_ok=True)
                partial = path.with_name(path.name + PARTIAL_SUFFIX)
                partial.write_bytes(contents)
                partial.replace(path)
        return [theme.name for theme, _ in written]
