from objectselector.catalog.details.model import FootpathDetails
from objectselector.catalog.parts import object_parts
from objectselector.catalog.previews.source import PreviewSource
from objectselector.catalog.record import PartKind
from objectselector.graphics.slots import EmptySlot, ImageSlot
from objectselector.objects.types import ObjectType


def surface(*, is_queue: bool) -> FootpathDetails:
    return FootpathDetails(kind="footpath", is_queue=is_queue, editor_only=False, support_type=None)


def digests(source: PreviewSource) -> dict[PartKind, str]:
    return {part.kind: part.digest for part in object_parts(source)}


def test_legacy_footpath_shares_fingerprints_with_objects_made_of_its_parts(slots: tuple[ImageSlot, ...]) -> None:
    legacy = digests(PreviewSource(object_type=ObjectType.FOOTPATH, slots=slots, details=None))
    path = PreviewSource(
        object_type=ObjectType.FOOTPATH_SURFACE, slots=(slots[71], *slots[0:51]), details=surface(is_queue=False)
    )
    queue = PreviewSource(
        object_type=ObjectType.FOOTPATH_SURFACE, slots=(slots[72], *slots[51:71]), details=surface(is_queue=True)
    )
    railings = PreviewSource(object_type=ObjectType.FOOTPATH_RAILINGS, slots=(slots[0], *slots[73:165]), details=None)
    assert set(legacy) == {PartKind.PATH, PartKind.QUEUE, PartKind.RAILINGS}
    assert digests(path) == {PartKind.PATH: legacy[PartKind.PATH]}
    assert digests(queue) == {PartKind.QUEUE: legacy[PartKind.QUEUE]}
    assert digests(railings) == {PartKind.RAILINGS: legacy[PartKind.RAILINGS]}


def test_different_images_give_different_fingerprints(slots: tuple[ImageSlot, ...]) -> None:
    first = PreviewSource(object_type=ObjectType.FOOTPATH_SURFACE, slots=slots[0:52], details=surface(is_queue=False))
    second = PreviewSource(object_type=ObjectType.FOOTPATH_SURFACE, slots=slots[1:53], details=surface(is_queue=False))
    assert digests(first)[PartKind.PATH] != digests(second)[PartKind.PATH]


def test_short_or_blank_image_runs_have_no_fingerprint(slots: tuple[ImageSlot, ...]) -> None:
    short = PreviewSource(object_type=ObjectType.FOOTPATH_SURFACE, slots=slots[:20], details=surface(is_queue=False))
    blank = PreviewSource(
        object_type=ObjectType.FOOTPATH_SURFACE, slots=(EmptySlot(),) * 60, details=surface(is_queue=False)
    )
    assert object_parts(short) == ()
    assert object_parts(blank) == ()


def test_other_object_types_have_no_parts(slots: tuple[ImageSlot, ...]) -> None:
    assert object_parts(PreviewSource(object_type=ObjectType.WALL, slots=slots, details=None)) == ()
