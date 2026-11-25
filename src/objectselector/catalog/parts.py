import hashlib
from typing import Final

from objectselector.catalog.details.model import FootpathDetails
from objectselector.catalog.previews.source import PreviewSource
from objectselector.catalog.record import ObjectPart, PartKind
from objectselector.objects.types import ObjectType

DIGEST_SIZE: Final = 16
PATH_IMAGE_COUNT: Final = 51
QUEUE_IMAGE_COUNT: Final = 20
RAILINGS_IMAGE_COUNT: Final = 92
LEGACY_PATH_START: Final = 0
LEGACY_QUEUE_START: Final = 51
LEGACY_RAILINGS_START: Final = 73
JSON_PART_START: Final = 1


def images_digest(source: PreviewSource, start: int, count: int) -> str | None:
    """Fingerprints a run of images exactly; a run that is cut short or shows nothing has no fingerprint."""
    if start + count > len(source.slots):
        return None
    sprites = [source.sprite(index) for index in range(start, start + count)]
    if all(sprite.is_empty for sprite in sprites):
        return None
    hasher = hashlib.blake2b(digest_size=DIGEST_SIZE)
    for sprite in sprites:
        hasher.update(f"{sprite.width}x{sprite.height}@{sprite.x_offset},{sprite.y_offset};".encode())
        hasher.update(sprite.pixels.tobytes())
    return hasher.hexdigest()


def part(source: PreviewSource, kind: PartKind, start: int, count: int) -> tuple[ObjectPart, ...]:
    digest = images_digest(source, start, count)
    return (ObjectPart(kind=kind, digest=digest),) if digest is not None else ()


def object_parts(source: PreviewSource) -> tuple[ObjectPart, ...]:
    """Fingerprints the path, queue and railings images of footpath objects.

    A legacy footpath holds all three; path surfaces and railings objects each hold one. Equal fingerprints mean
    the parts look the same in the game, whichever kind of object carries them.
    """
    match source.object_type:
        case ObjectType.FOOTPATH:
            return (
                *part(source, PartKind.PATH, LEGACY_PATH_START, PATH_IMAGE_COUNT),
                *part(source, PartKind.QUEUE, LEGACY_QUEUE_START, QUEUE_IMAGE_COUNT),
                *part(source, PartKind.RAILINGS, LEGACY_RAILINGS_START, RAILINGS_IMAGE_COUNT),
            )
        case ObjectType.FOOTPATH_SURFACE:
            details = source.details
            if isinstance(details, FootpathDetails) and details.is_queue:
                return part(source, PartKind.QUEUE, JSON_PART_START, QUEUE_IMAGE_COUNT)
            return part(source, PartKind.PATH, JSON_PART_START, PATH_IMAGE_COUNT)
        case ObjectType.FOOTPATH_RAILINGS:
            return part(source, PartKind.RAILINGS, JSON_PART_START, RAILINGS_IMAGE_COUNT)
        case _:
            return ()
