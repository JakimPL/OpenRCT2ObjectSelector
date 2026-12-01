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

    Each theme has one file named after its token, which stays the same through renames. A file is rewritten only
    when its contents change, and a new file replaces the old one in one step, so the game never reads half a file.
    Files of deleted themes stay, since parks exported earlier still load them.
    """

    def __init__(self, directory: Path, pictures: IconPictures) -> None:
        self.directory = directory
        self.pictures = pictures

    def path(self, theme: CustomThemeEntry) -> Path:
        return self.directory / f"{group_identifier(theme.token)}{PARK_OBJECT_SUFFIX}"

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
            path = self.path(theme)
            if not path.is_file() or path.read_bytes() != contents:
                result.append((theme, contents))
        return result

    def pending(self, themes: list[CustomThemeEntry], view: CatalogView) -> list[str]:
        """Names of the themes an install would write."""
        return [theme.name for theme, _ in self.changed(themes, view)]

    def install(self, themes: list[CustomThemeEntry], view: CatalogView) -> list[str]:
        """Writes the files that are missing or out of date; returns the names of the themes written."""
        written = self.changed(themes, view)
        self.directory.mkdir(parents=True, exist_ok=True)
        for theme, contents in written:
            path = self.path(theme)
            partial = path.with_name(path.name + PARTIAL_SUFFIX)
            partial.write_bytes(contents)
            partial.replace(path)
        return [theme.name for theme, _ in written]
