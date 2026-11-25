import io
import json
import zipfile
import zlib
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Final, Protocol

from PIL import Image, UnidentifiedImageError

from objectselector.errors import ImageReferenceError, MissingImageSourceError, ObjectFormatError
from objectselector.formats.parkobj.manifest import ImageEntry, ImageSpecification, ParkObjectManifest
from objectselector.formats.parkobj.references import ImageReference, ReferenceKind, parse_reference
from objectselector.formats.parkobj.sources import ImageSourceLibrary
from objectselector.graphics.gx import GxArchive, read_gx
from objectselector.graphics.importer import CropBox, import_image
from objectselector.graphics.slots import ArchiveSlot, DeferredSlot, EmptySlot, ImageSlot
from objectselector.graphics.sprite import Sprite

MANIFEST_NAME: Final = "object.json"
MANIFEST_ENCODING: Final = "utf-8-sig"
JSON_SUFFIX: Final = ".json"


class ObjectFiles(Protocol):
    """Access to the files bundled with one JSON object, by their path inside the object."""

    def read(self, name: str) -> bytes: ...


@dataclass
class ZipObjectFiles:
    """Files of a ``.parkobj`` archive, read lazily from the archive bytes."""

    archive_bytes: bytes
    _names: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        with zipfile.ZipFile(io.BytesIO(self.archive_bytes)) as archive:
            self._names = {name.lower(): name for name in archive.namelist()}

    def read(self, name: str) -> bytes:
        actual = self._names.get(name.replace("\\", "/").lower())
        if actual is None:
            raise MissingImageSourceError(name)
        try:
            with zipfile.ZipFile(io.BytesIO(self.archive_bytes)) as archive:
                return archive.read(actual)
        except (zipfile.BadZipFile, zlib.error) as error:
            raise ObjectFormatError(str(error)) from error


@dataclass(frozen=True)
class DirectoryObjectFiles:
    """Files next to a plain ``.json`` object, as shipped in OpenRCT2's data folder."""

    directory: Path

    def read(self, name: str) -> bytes:
        path = self.directory / name
        if not path.is_file():
            raise MissingImageSourceError(name)
        return path.read_bytes()


@dataclass(frozen=True)
class ParkObject:
    """A JSON object with its image table; ``problems`` lists image sources that couldn't be found."""

    manifest: ParkObjectManifest
    images: tuple[ImageSlot, ...]
    problems: tuple[str, ...]


class ImageTableBuilder:
    """Turns the ``images`` list of a manifest into image slots, sharing decoded sheets within one object."""

    def __init__(self, files: ObjectFiles, library: ImageSourceLibrary) -> None:
        self.files = files
        self.library = library
        self.load_picture = cache(self.read_picture)
        self.load_archive = cache(self.read_archive)
        self.problems: list[str] = []

    def read_picture(self, name: str) -> Image.Image:
        try:
            return Image.open(io.BytesIO(self.files.read(name)))
        except UnidentifiedImageError as error:
            raise ImageReferenceError(name) from error

    def read_archive(self, name: str) -> GxArchive:
        return read_gx(self.files.read(name))

    def build(self, specifications: tuple[ImageSpecification, ...]) -> tuple[ImageSlot, ...]:
        slots: list[ImageSlot] = []
        for specification in specifications:
            slots.extend(self.slots_for(specification))
        return tuple(slots)

    def slots_for(self, specification: ImageSpecification) -> list[ImageSlot]:
        if isinstance(specification, str):
            return self.reference_slots(parse_reference(specification), x_override=None, y_override=None)
        if specification.gx is not None:
            return self.reference_slots(
                parse_reference(specification.gx), x_override=specification.x, y_override=specification.y
            )
        if specification.path is not None:
            return [self.picture_slot(specification)]
        return [EmptySlot()]

    def reference_slots(
        self, reference: ImageReference, *, x_override: int | None, y_override: int | None
    ) -> list[ImageSlot]:
        if reference.kind == ReferenceKind.EMPTY:
            return [EmptySlot()]
        if reference.kind == ReferenceKind.FILE:
            return [self.picture_slot(ImageEntry(path=reference.source, x=x_override, y=y_override))]
        try:
            archive = self.archive_for(reference)
        except MissingImageSourceError as error:
            self.problems.append(str(error))
            return [EmptySlot() for _ in reference.indices or (0,)]
        indices = reference.indices if reference.indices is not None else tuple(range(len(archive)))
        return [
            ArchiveSlot(archive=archive, index=index, x_override=x_override, y_override=y_override) for index in indices
        ]

    def archive_for(self, reference: ImageReference) -> GxArchive:
        match reference.kind:
            case ReferenceKind.G1:
                return self.library.g1
            case ReferenceKind.CSG:
                return self.library.csg
            case ReferenceKind.LEGACY_OBJECT:
                return self.library.legacy_archive(reference.source)
            case ReferenceKind.ARCHIVE:
                return self.load_archive(reference.source)
            case _:
                raise ImageReferenceError(reference.source)

    def picture_slot(self, entry: ImageEntry) -> ImageSlot:
        def load() -> Sprite:
            path = entry.path if entry.path is not None else ""
            crop = CropBox(x=entry.source_x, y=entry.source_y, width=entry.source_width, height=entry.source_height)
            try:
                pixels = import_image(self.load_picture(path), crop, keep_palette=entry.keeps_palette)
            except OSError as error:
                raise ImageReferenceError(path) from error
            return Sprite(pixels=pixels, x_offset=entry.x or 0, y_offset=entry.y or 0)

        return DeferredSlot(loader=load)


def parse_manifest(raw: bytes) -> ParkObjectManifest:
    try:
        return ParkObjectManifest.model_validate(json.loads(raw.decode(MANIFEST_ENCODING)))
    except (ValueError, UnicodeDecodeError) as error:
        raise ObjectFormatError(str(error)) from error


def read_park_object(manifest: ParkObjectManifest, files: ObjectFiles, library: ImageSourceLibrary) -> ParkObject:
    builder = ImageTableBuilder(files, library)
    images = builder.build(manifest.images)
    return ParkObject(manifest=manifest, images=images, problems=tuple(builder.problems))


def open_object_files(path: Path) -> ObjectFiles:
    if path.suffix.lower() == JSON_SUFFIX:
        return DirectoryObjectFiles(path.parent)
    try:
        return ZipObjectFiles(path.read_bytes())
    except zipfile.BadZipFile as error:
        raise ObjectFormatError(str(error)) from error


def manifest_name(path: Path) -> str:
    return path.name if path.suffix.lower() == JSON_SUFFIX else MANIFEST_NAME


def read_manifest_file(path: Path) -> ParkObjectManifest:
    """Reads only the manifest of a ``.parkobj`` archive or a plain ``.json`` object."""
    return parse_manifest(open_object_files(path).read(manifest_name(path)))


def read_park_object_file(path: Path, library: ImageSourceLibrary) -> ParkObject:
    """Reads a zipped ``.parkobj`` or a plain ``.json`` object together with its image table."""
    files = open_object_files(path)
    return read_park_object(parse_manifest(files.read(manifest_name(path))), files, library)
