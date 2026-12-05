from pathlib import Path
from typing import Protocol

from objectselector.browse.view import CatalogView, CustomThemeEntry
from objectselector.custom_themes.group_object import group_file
from objectselector.custom_themes.keys import group_identifier
from objectselector.export.generated import PARK_OBJECT_SUFFIX, GeneratedFile, GeneratedWriter
from objectselector.graphics.sprite import Sprite


class IconPictures(Protocol):
    """Finds the picture an object file shows first, for the tab of a theme of yours."""

    def picture(self, path: str) -> Sprite | None: ...


class TabInstaller:
    """Writes the scenery groups of themes of yours into OpenRCT2's object folder, so they show as tabs in the game.

    Each theme has one file named after its token, which stays the same through renames; a theme taken over from a
    file found in the object folder keeps that file, so the game sees one object per theme. Files of deleted themes
    stay, since parks exported earlier load them.
    """

    def __init__(self, directory: Path, pictures: IconPictures, writer: GeneratedWriter) -> None:
        self.directory = directory
        self.pictures = pictures
        self.writer = writer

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

    def files(self, themes: list[CustomThemeEntry], view: CatalogView) -> list[GeneratedFile]:
        """The group files of the themes that have members to show."""
        return [
            GeneratedFile(name=theme.name, path=self.path(theme, view), contents=self.contents(theme, view))
            for theme in themes
            if theme.members
        ]

    def pending(self, themes: list[CustomThemeEntry], view: CatalogView) -> list[str]:
        """Names of the themes an install would write."""
        return self.writer.pending(self.files(themes, view))

    def install(self, themes: list[CustomThemeEntry], view: CatalogView) -> list[str]:
        """Writes the files that are missing or out of date; returns the names of the themes written."""
        return self.writer.write(self.files(themes, view))
