from pathlib import Path

from objectselector.browse.palettes import palettes_of
from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.custom_palettes.keys import palette_identifier, token_of_key
from objectselector.custom_palettes.water_object import water_file
from objectselector.export.generated import PARK_OBJECT_SUFFIX, GeneratedFile, GeneratedWriter


class PaletteInstaller:
    """Writes the water objects of palettes of yours into OpenRCT2's object folder, so parks can load them.

    Each palette has one file named after its token, which stays the same through renames; a palette taken over from
    a file found in the object folder keeps that file, so the game sees one object per palette. Files of deleted
    palettes stay, since parks exported earlier load them.
    """

    def __init__(self, directory: Path, writer: GeneratedWriter) -> None:
        self.directory = directory
        self.writer = writer

    def file(self, entry: ObjectEntry, view: CatalogView) -> GeneratedFile:
        token = token_of_key(entry.key)
        palettes = palettes_of(entry)
        if token is None or palettes is None:
            raise ValueError(f"{entry.key} is no palette of yours")
        exported = view.exported.palettes.get(entry.key)
        path = (
            Path(exported.path)
            if exported is not None
            else self.directory / f"{palette_identifier(token)}{PARK_OBJECT_SUFFIX}"
        )
        return GeneratedFile(name=entry.name, path=path, contents=water_file(token, entry.name, palettes))

    def pending(self, entries: list[ObjectEntry], view: CatalogView) -> list[str]:
        """Names of the palettes an install would write."""
        return self.writer.pending([self.file(entry, view) for entry in entries])

    def install(self, entries: list[ObjectEntry], view: CatalogView) -> list[str]:
        """Writes the files that are missing or out of date; returns the names of the palettes written."""
        return self.writer.write([self.file(entry, view) for entry in entries])
