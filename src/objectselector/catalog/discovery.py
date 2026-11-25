from dataclasses import dataclass
from pathlib import Path
from typing import Final

from objectselector.catalog.record import FileFormat, SourceKind

SUFFIX_FORMATS: Final[dict[str, FileFormat]] = {
    ".dat": FileFormat.DAT,
    ".parkobj": FileFormat.PARKOBJ,
    ".json": FileFormat.JSON,
}
CUSTOM_FORMATS: Final = frozenset({FileFormat.DAT, FileFormat.PARKOBJ})


@dataclass(frozen=True)
class ObjectSource:
    """A file to index, with where it came from and how to read it."""

    path: Path
    source: SourceKind
    file_format: FileFormat


def file_format_of(path: Path) -> FileFormat | None:
    return SUFFIX_FORMATS.get(path.suffix.lower())


def find_sources(directory: Path, source: SourceKind, formats: frozenset[FileFormat]) -> list[ObjectSource]:
    if not directory.is_dir():
        return []
    found: list[ObjectSource] = []
    for path in sorted(directory.rglob("*")):
        file_format = file_format_of(path)
        if file_format in formats and path.is_file():
            found.append(ObjectSource(path=path, source=source, file_format=file_format))
    return found


def discover_objects(*, custom_directory: Path, built_in_directory: Path) -> list[ObjectSource]:
    """Lists object files the way OpenRCT2 scans them: DAT and parkobj files from the user, all formats built in."""
    return find_sources(custom_directory, SourceKind.CUSTOM, CUSTOM_FORMATS) + find_sources(
        built_in_directory, SourceKind.BUILT_IN, frozenset(FileFormat)
    )
