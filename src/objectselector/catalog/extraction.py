import re
from dataclasses import dataclass
from typing import Final

from pydantic import JsonValue

from objectselector.catalog.details.reading import json_details, legacy_details
from objectselector.catalog.discovery import ObjectSource
from objectselector.catalog.parts import object_parts
from objectselector.catalog.previews.registry import build_views
from objectselector.catalog.previews.source import BuiltView, PreviewSource
from objectselector.catalog.record import (
    NO_TRAITS,
    ExportedTheme,
    FileFormat,
    FileStamp,
    LoadStatus,
    ObjectRecord,
)
from objectselector.catalog.traits import json_traits, legacy_traits
from objectselector.custom_themes.keys import token_of_identifier
from objectselector.errors import ObjectFormatError, UnsupportedObjectError
from objectselector.formats.dat.reader import LegacyObject, read_legacy_object
from objectselector.formats.parkobj.manifest import ParkObjectManifest
from objectselector.formats.parkobj.reader import ParkObject, read_park_object_file
from objectselector.formats.parkobj.sources import ImageSourceLibrary
from objectselector.graphics.slots import archive_slots
from objectselector.graphics.sprite import Sprite
from objectselector.objects.reference import JsonReference, LegacyReference, normalize_version

CONTROL_CHARACTERS: Final = re.compile(r"[\x00-\x1f�]+")
REPEATED_SPACES: Final = re.compile(r"\s{2,}")
ORIGINAL_ID_SEPARATOR: Final = "|"
ORIGINAL_ID_NAME_FIELD: Final = 1


@dataclass(frozen=True)
class Extraction:
    """A catalog record and the sprites that show the object, or no sprites when the file is unreadable."""

    record: ObjectRecord
    views: tuple[Sprite, ...]


def clean_text(text: str | None) -> str | None:
    """Removes RCT2 formatting codes and undecodable characters from a display name."""
    if text is None:
        return None
    cleaned = REPEATED_SPACES.sub(" ", CONTROL_CHARACTERS.sub(" ", text)).strip()
    return cleaned or None


def failed_record(stamp: FileStamp, source: ObjectSource, error: ObjectFormatError) -> ObjectRecord:
    status = LoadStatus.UNSUPPORTED if isinstance(error, UnsupportedObjectError) else LoadStatus.BROKEN
    return ObjectRecord(
        stamp=stamp,
        source=source.source,
        file_format=source.file_format,
        status=status,
        problem=str(error),
        object_type=None,
        reference=None,
        name=None,
        authors=(),
        scenery_group=None,
        group_members=(),
        exported_theme=None,
        legacy_identifier=None,
        image_count=0,
        traits=NO_TRAITS,
        details=None,
        views=(),
        parts=(),
    )


def sprites_of(views: tuple[BuiltView, ...]) -> tuple[Sprite, ...]:
    return tuple(built.sprite for built in views)


def legacy_extraction(stamp: FileStamp, source: ObjectSource, legacy: LegacyObject) -> Extraction:
    details = legacy_details(legacy)
    preview = PreviewSource(object_type=legacy.object_type, slots=archive_slots(legacy.images), details=details)
    views = build_views(preview)
    record = ObjectRecord(
        stamp=stamp,
        source=source.source,
        file_format=source.file_format,
        status=LoadStatus.OK,
        problem=None,
        object_type=legacy.object_type,
        reference=LegacyReference(descriptor=legacy.descriptor),
        name=clean_text(legacy.name),
        authors=(),
        scenery_group=legacy.scenery_group.identifier if legacy.scenery_group is not None else None,
        group_members=tuple(item.identifier for item in legacy.group_items),
        exported_theme=None,
        legacy_identifier=legacy.descriptor.identifier,
        image_count=len(legacy.images),
        traits=legacy_traits(legacy),
        details=details,
        views=tuple(built.view for built in views),
        parts=object_parts(preview),
    )
    return Extraction(record=record, views=sprites_of(views))


def original_name(original_identifier: str | None) -> str | None:
    """Takes the DAT name out of an ``originalId`` such as ``00000001|TREE1   |12345678``."""
    if original_identifier is None:
        return None
    fields = original_identifier.split(ORIGINAL_ID_SEPARATOR)
    if len(fields) <= ORIGINAL_ID_NAME_FIELD:
        return None
    return fields[ORIGINAL_ID_NAME_FIELD].strip() or None


def json_group_members(properties: dict[str, JsonValue]) -> tuple[str, ...]:
    entries = properties.get("entries")
    if not isinstance(entries, list):
        return ()
    return tuple(entry for entry in entries if isinstance(entry, str))


def exported_theme(manifest: ParkObjectManifest) -> ExportedTheme | None:
    """Recognizes a scenery group the selector exported by its identifier, which carries the theme's token.

    The marker adds the tab's icon; a marker naming another theme than the identifier means the file was edited by
    hand, so it is taken as an ordinary group.
    """
    token = token_of_identifier(manifest.identifier)
    marker = manifest.selector
    if token is None or (marker is not None and marker.theme != token):
        return None
    return ExportedTheme(token=token, icon=marker.icon if marker is not None else None)


def park_extraction(stamp: FileStamp, source: ObjectSource, park_object: ParkObject) -> Extraction:
    manifest = park_object.manifest
    details = json_details(manifest.object_type, manifest.properties)
    preview = PreviewSource(object_type=manifest.object_type, slots=park_object.images, details=details)
    views = build_views(preview)
    record = ObjectRecord(
        stamp=stamp,
        source=source.source,
        file_format=source.file_format,
        status=LoadStatus.OK,
        problem="; ".join(park_object.problems) or None,
        object_type=manifest.object_type,
        reference=JsonReference(
            object_type=manifest.object_type,
            identifier=manifest.identifier,
            version=normalize_version(manifest.version),
        ),
        name=clean_text(manifest.name),
        authors=manifest.authors,
        scenery_group=manifest.scenery_group,
        group_members=json_group_members(manifest.properties),
        exported_theme=exported_theme(manifest),
        legacy_identifier=original_name(manifest.original_identifier),
        image_count=len(park_object.images),
        traits=json_traits(manifest.object_type, manifest.properties),
        details=details,
        views=tuple(built.view for built in views),
        parts=object_parts(preview),
    )
    return Extraction(record=record, views=sprites_of(views))


def stamp_of(source: ObjectSource) -> FileStamp:
    status = source.path.stat()
    return FileStamp(path=str(source.path), size=status.st_size, modified=status.st_mtime)


def extract(source: ObjectSource, library: ImageSourceLibrary) -> Extraction:
    """Reads one object file into a record; unreadable files become records that say why."""
    stamp = stamp_of(source)
    try:
        if source.file_format == FileFormat.DAT:
            return legacy_extraction(stamp, source, read_legacy_object(source.path.read_bytes()))
        return park_extraction(stamp, source, read_park_object_file(source.path, library))
    except ObjectFormatError as error:
        return Extraction(record=failed_record(stamp, source, error), views=())
