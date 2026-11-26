from dataclasses import dataclass
from typing import Final

from objectselector.browse.view import CatalogView
from objectselector.formats.park.container import ChunkId, ParkContainer
from objectselector.formats.park.objects_chunk import ObjectList, read_object_list
from objectselector.formats.park.usage import ParkUsage, read_park_usage
from objectselector.objects.reference import JsonReference, ObjectReference
from objectselector.objects.types import ObjectType

ALWAYS_USED_TYPES: Final = frozenset(
    {ObjectType.WATER, ObjectType.CLIMATE, ObjectType.PEEP_NAMES, ObjectType.PEEP_ANIMATIONS}
)


@dataclass(frozen=True)
class ParkObject:
    """One loaded object of a park: where it sits, which catalog object it is, and how the park treats it.

    ``key`` is ``None`` for objects the catalog does not know. ``in_use`` is true when the map or a ride refers to
    the object, and for the kinds every park needs (water, climate, guest names and animations). ``passive``
    marks scenery the park shows but keeps out of the building menus.
    """

    object_type: ObjectType
    slot: int
    reference: ObjectReference
    key: str | None
    in_use: bool
    passive: bool

    @property
    def name(self) -> str:
        if isinstance(self.reference, JsonReference):
            return self.reference.identifier
        return self.reference.descriptor.identifier


@dataclass(frozen=True)
class ParkContents:
    objects: tuple[ParkObject, ...]
    object_list: ObjectList
    usage: ParkUsage


def read_park_contents(view: CatalogView, container: ParkContainer) -> ParkContents:
    """Lists what a park loads, matched to the catalog and marked with the park's use of each object."""
    object_list = read_object_list(container.chunk(ChunkId.OBJECTS))
    usage = read_park_usage(container)
    objects = tuple(
        ParkObject(
            object_type=object_type,
            slot=slot,
            reference=reference,
            key=view.resolve(reference, object_type),
            in_use=object_type in ALWAYS_USED_TYPES or usage.uses(object_type, slot),
            passive=usage.is_passive(object_type, slot),
        )
        for object_type, slots in object_list.lists.items()
        for slot, reference in enumerate(slots)
        if reference is not None
    )
    return ParkContents(objects=objects, object_list=object_list, usage=usage)
