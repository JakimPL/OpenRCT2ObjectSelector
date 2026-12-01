from objectselector.catalog.record import NO_TRAITS, FileFormat, FileStamp, LoadStatus, ObjectRecord, SourceKind
from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.objects.reference import JsonReference, LegacyReference
from objectselector.objects.types import ObjectType


def legacy_record(
    path: str, name: str, *, object_type_code: int, members: tuple[str, ...] = (), status: LoadStatus = LoadStatus.OK
) -> ObjectRecord:
    """A readable DAT object record; scenery groups pass the names they list in ``members``."""
    descriptor = LegacyDescriptor(flags=object_type_code, name=name.ljust(8), checksum=len(path))
    return ObjectRecord(
        stamp=FileStamp(path=path, size=1, modified=0.0),
        source=SourceKind.CUSTOM,
        file_format=FileFormat.DAT,
        status=status,
        problem=None,
        object_type=descriptor.object_type,
        reference=LegacyReference(descriptor=descriptor),
        name=f"{name} name",
        authors=(),
        scenery_group=None,
        group_members=members,
        exported_theme=None,
        legacy_identifier=name,
        image_count=4,
        traits=NO_TRAITS,
        details=None,
        views=(),
        parts=(),
    )


def json_record(path: str, identifier: str, object_type: ObjectType) -> ObjectRecord:
    return legacy_record(path, "UNUSED", object_type_code=1).model_copy(
        update={
            "file_format": FileFormat.PARKOBJ,
            "object_type": object_type,
            "reference": JsonReference(object_type=object_type, identifier=identifier, version="1.0.0"),
            "legacy_identifier": None,
            "name": identifier,
        }
    )
