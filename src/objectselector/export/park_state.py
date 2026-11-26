from collections.abc import Callable
from dataclasses import dataclass

from objectselector.export.injection import ParkSlot, ParkState
from objectselector.formats.park.container import ChunkId, ParkContainer
from objectselector.formats.park.objects_chunk import read_object_list
from objectselector.formats.park.research import read_research
from objectselector.formats.park.restricted import read_restricted
from objectselector.formats.park.usage import read_park_usage
from objectselector.objects.reference import JsonReference, ObjectReference
from objectselector.objects.types import ObjectType


@dataclass(frozen=True)
class Identified:
    """How the caller knows an object of a park: the identity its wishes use, and a name to show."""

    identity: str
    name: str


type Identify = Callable[[ObjectType, ObjectReference], Identified]


def file_name(reference: ObjectReference) -> str:
    """The name an object goes by in files: a JSON identifier or a DAT name."""
    if isinstance(reference, JsonReference):
        return reference.identifier
    return reference.descriptor.identifier


def identify_by_reference(_object_type: ObjectType, reference: ObjectReference) -> Identified:
    """Knows objects by their exact file identity, for use without a catalog."""
    return Identified(identity=reference.key, name=file_name(reference))


@dataclass(frozen=True)
class ReadPark:
    state: ParkState
    rides_exact: bool


def read_park_state(container: ParkContainer, identify: Identify) -> ReadPark:
    """Gathers what the injection rules need from a park: its objects, their use, and its two availability lists."""
    object_list = read_object_list(container.chunk(ChunkId.OBJECTS))
    usage = read_park_usage(container)
    slots: list[ParkSlot] = []
    for object_type, references in object_list.lists.items():
        for slot, reference in enumerate(references):
            if reference is None:
                continue
            known = identify(object_type, reference)
            slots.append(
                ParkSlot(
                    object_type=object_type,
                    slot=slot,
                    identity=known.identity,
                    name=known.name,
                    in_use=usage.uses(object_type, slot),
                    passive=usage.is_passive(object_type, slot),
                )
            )
    restricted = container.find(ChunkId.RESTRICTED_OBJECTS)
    research = container.find(ChunkId.RESEARCH)
    state = ParkState(
        slots=tuple(slots),
        object_list=object_list,
        restricted=read_restricted(restricted) if restricted is not None else (),
        research=read_research(research) if research is not None else None,
    )
    return ReadPark(state=state, rides_exact=usage.rides_exact)
