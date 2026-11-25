from pathlib import Path
from typing import Final

from objectselector.formats.dat.reader import read_legacy_descriptor
from objectselector.formats.parkobj.reader import read_manifest_file
from objectselector.objects.reference import JsonReference, LegacyReference, ObjectReference, normalize_version

LEGACY_SUFFIX: Final = ".dat"


def reference_for_file(path: Path) -> ObjectReference:
    """Builds the reference a park uses for the object stored in ``path``, reading only its header or manifest."""
    if path.suffix.lower() == LEGACY_SUFFIX:
        return LegacyReference(descriptor=read_legacy_descriptor(path))
    manifest = read_manifest_file(path)
    return JsonReference(
        object_type=manifest.object_type,
        identifier=manifest.identifier,
        version=normalize_version(manifest.version),
    )
