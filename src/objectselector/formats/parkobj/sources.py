from functools import cached_property, lru_cache
from pathlib import Path
from typing import Final

from objectselector.errors import MissingImageSourceError, ObjectFormatError
from objectselector.formats.dat.reader import read_legacy_file
from objectselector.graphics.gx import GxArchive, read_gx, read_split_archive

LEGACY_ARCHIVE_CACHE_SIZE: Final = 256
DAT_SUFFIX: Final = ".dat"


class ImageSourceLibrary:
    """Image tables shared between objects: g1.dat, RCT1's CSG files and original RCT2 objects.

    Each source is read once and kept, because many JSON objects point into the same files.
    """

    def __init__(
        self,
        *,
        g1_file: Path,
        csg_files: tuple[Path, Path] | None,
        legacy_object_directory: Path,
    ) -> None:
        self.g1_file = g1_file
        self.csg_files = csg_files
        self.legacy_object_directory = legacy_object_directory
        self.legacy_archive = lru_cache(maxsize=LEGACY_ARCHIVE_CACHE_SIZE)(self.read_legacy_archive)

    @cached_property
    def g1(self) -> GxArchive:
        return read_gx(self.g1_file.read_bytes())

    @cached_property
    def csg(self) -> GxArchive:
        if self.csg_files is None:
            raise MissingImageSourceError("$CSG")
        index_file, data_file = self.csg_files
        return read_split_archive(index_file.read_bytes(), data_file.read_bytes())

    @cached_property
    def legacy_files(self) -> dict[str, Path]:
        """Original object files by lower-case name, since references and files differ in letter case."""
        if not self.legacy_object_directory.is_dir():
            return {}
        return {
            path.name.lower(): path
            for path in self.legacy_object_directory.iterdir()
            if path.suffix.lower() == DAT_SUFFIX
        }

    def read_legacy_archive(self, file_name: str) -> GxArchive:
        path = self.legacy_files.get(file_name.lower())
        if path is None:
            raise MissingImageSourceError(file_name)
        try:
            return read_legacy_file(path).images
        except ObjectFormatError as error:
            raise MissingImageSourceError(file_name) from error
