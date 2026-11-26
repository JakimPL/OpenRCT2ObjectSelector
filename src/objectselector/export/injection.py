from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final

from objectselector.export.limits import OBJECT_LIMITS, PARK_FILE_TYPES, SINGLE
from objectselector.formats.park.container import ChunkId, ParkContainer
from objectselector.formats.park.objects_chunk import ObjectList, ObjectSlot, write_object_list
from objectselector.formats.park.research import Research, ResearchItem, write_research
from objectselector.formats.park.restricted import PASSIVE_TYPES, RestrictedSlot, write_restricted
from objectselector.objects.reference import LegacyReference, ObjectReference
from objectselector.objects.types import ObjectType

PROTECTED_TYPES: Final = frozenset(
    {ObjectType.WATER, ObjectType.CLIMATE, ObjectType.PEEP_NAMES, ObjectType.PEEP_ANIMATIONS}
)
REQUIRED_TYPES: Final = frozenset(
    {
        ObjectType.RIDE,
        ObjectType.STATION,
        ObjectType.TERRAIN_SURFACE,
        ObjectType.TERRAIN_EDGE,
        ObjectType.FOOTPATH_SURFACE,
        ObjectType.FOOTPATH_RAILINGS,
        ObjectType.PARK_ENTRANCE,
    }
)
RESEARCHED_TYPES: Final = frozenset({ObjectType.RIDE, ObjectType.SCENERY_GROUP})


class Wish(StrEnum):
    """What the selection says about an object."""

    KEEP = "keep"
    REJECT = "reject"
    UNDECIDED = "undecided"


class NewRides(StrEnum):
    """How rides and themes added to a park reach the player: at once, or through research."""

    AVAILABLE = "available"
    RESEARCH = "research"


class UnusedUndecided(StrEnum):
    KEEP = "keep"
    REMOVE = "remove"


class UsedUndecided(StrEnum):
    LEAVE = "leave"
    PASSIVE = "passive"


class KeptPassive(StrEnum):
    LEAVE = "leave"
    BUILDABLE = "buildable"


@dataclass(frozen=True)
class InjectionOptions:
    new_rides: NewRides
    unused_undecided: UnusedUndecided
    used_undecided: UsedUndecided
    kept_passive: KeptPassive


@dataclass(frozen=True)
class ParkSlot:
    """One object the park loads. ``identity`` names the object the same way the selection's wishes do."""

    object_type: ObjectType
    slot: int
    identity: str
    name: str
    in_use: bool
    passive: bool


@dataclass(frozen=True)
class ResearchFacts:
    """What a research entry needs to know about a ride or theme besides its slot."""

    kind: int
    base_ride_type: int
    category: int


@dataclass(frozen=True)
class Addition:
    """An object the selection keeps, ready to be added where the park lacks it."""

    object_type: ObjectType
    identity: str
    name: str
    reference: ObjectReference
    research: ResearchFacts | None


@dataclass(frozen=True)
class ParkState:
    slots: tuple[ParkSlot, ...]
    object_list: ObjectList
    restricted: tuple[RestrictedSlot, ...]
    research: Research | None


@dataclass(frozen=True)
class Wanted:
    """The selection as the injection sees it: a wish per object, and the kept objects with their files."""

    wishes: dict[str, Wish]
    additions: tuple[Addition, ...]


class Outcome(StrEnum):
    """What an injection does with an object.

    ``CONFLICT`` is a rejected object that stays buildable because it is in use and its kind has no passive
    state. ``PROTECTED`` is an object the park cannot do without. ``NOT_REPLACED`` is a single-slot kind (such
    as water) where the selection keeps several objects, so the park's own stays. ``OVER_LIMIT`` is a kept
    object that found no free slot. ``OLD_PATH`` is a footpath of the original games, which OpenRCT2 split into
    separate surface, queue and railings objects.
    """

    ADDED = "added"
    REPLACED = "replaced"
    REMOVED = "removed"
    MADE_PASSIVE = "made_passive"
    MADE_BUILDABLE = "made_buildable"
    CONFLICT = "conflict"
    PROTECTED = "protected"
    NOT_REPLACED = "not_replaced"
    OVER_LIMIT = "over_limit"
    OLD_PATH = "old_path"


@dataclass
class InjectionReport:
    """The names of the objects behind each outcome, plus counts of kept objects that needed nothing."""

    names: dict[Outcome, list[str]] = field(default_factory=dict)
    already_present: int = 0
    skipped: int = 0

    def note(self, outcome: Outcome, name: str) -> None:
        self.names.setdefault(outcome, []).append(name)

    def of(self, outcome: Outcome) -> list[str]:
        return self.names.get(outcome, [])


@dataclass(frozen=True)
class InjectionPlan:
    object_list: ObjectList
    restricted: tuple[RestrictedSlot, ...]
    research: Research | None
    report: InjectionReport


@dataclass
class Draft:
    """The park's lists while a plan is being worked out."""

    lists: dict[ObjectType, list[ObjectSlot]]
    restricted: list[RestrictedSlot]
    report: InjectionReport
    removed: set[RestrictedSlot] = field(default_factory=set)
    new_research: list[ResearchItem] = field(default_factory=list)


def split_by_openrct2(reference: ObjectReference) -> bool:
    """Whether the object is a footpath of the original games; a park that lists one fails to open in OpenRCT2.

    OpenRCT2 ships each of these footpaths as separate surface, queue and railings objects.
    """
    return (
        isinstance(reference, LegacyReference)
        and reference.object_type == ObjectType.FOOTPATH
        and reference.descriptor.from_original_game
    )


def remove_or_protect(draft: Draft, item: ParkSlot, remaining: dict[ObjectType, int]) -> None:
    """Empties an unused slot, unless the park needs the object or it is the last of a kind the game requires."""
    last_of_kind = item.object_type in REQUIRED_TYPES and remaining[item.object_type] <= 1
    if item.object_type in PROTECTED_TYPES or last_of_kind:
        draft.report.note(Outcome.PROTECTED, item.name)
        return
    draft.lists[item.object_type][item.slot] = None
    draft.removed.add((item.object_type, item.slot))
    draft.report.note(Outcome.REMOVED, item.name)
    remaining[item.object_type] -= 1


def make_passive(draft: Draft, item: ParkSlot) -> bool:
    """Puts scenery on the restricted list; returns whether the object's kind has such a state."""
    if item.object_type not in PASSIVE_TYPES:
        return False
    if not item.passive:
        draft.restricted.append((item.object_type, item.slot))
        draft.report.note(Outcome.MADE_PASSIVE, item.name)
    return True


def settle_present(draft: Draft, park: ParkState, wanted: Wanted, options: InjectionOptions) -> None:
    """Applies the rule table to every object the park already loads."""
    remaining = {object_type: 0 for object_type in ObjectType}
    for item in park.slots:
        remaining[item.object_type] += 1
    for item in park.slots:
        wish = wanted.wishes.get(item.identity, Wish.UNDECIDED)
        if wish == Wish.KEEP:
            if item.passive and options.kept_passive == KeptPassive.BUILDABLE:
                draft.restricted.remove((item.object_type, item.slot))
                draft.report.note(Outcome.MADE_BUILDABLE, item.name)
        elif not item.in_use:
            if wish == Wish.REJECT or options.unused_undecided == UnusedUndecided.REMOVE:
                remove_or_protect(draft, item, remaining)
        elif wish == Wish.REJECT:
            if item.object_type in PROTECTED_TYPES:
                draft.report.note(Outcome.PROTECTED, item.name)
            elif not make_passive(draft, item):
                draft.report.note(Outcome.CONFLICT, item.name)
        elif options.used_undecided == UsedUndecided.PASSIVE:
            make_passive(draft, item)


def free_slot(slots: list[ObjectSlot], limit: int) -> int | None:
    """The first empty slot of a list, growing the list while the game's limit allows."""
    for index, slot in enumerate(slots):
        if slot is None:
            return index
    if len(slots) >= limit:
        return None
    slots.append(None)
    return len(slots) - 1


def add_object(draft: Draft, addition: Addition) -> None:
    """Puts a kept object into the first free slot and notes the research entry a ride or theme needs."""
    slots = draft.lists.setdefault(addition.object_type, [])
    slot = free_slot(slots, OBJECT_LIMITS[addition.object_type])
    if slot is None:
        draft.report.note(Outcome.OVER_LIMIT, addition.name)
        return
    slots[slot] = addition.reference
    draft.report.note(Outcome.ADDED, addition.name)
    facts = addition.research
    if facts is not None and addition.object_type in RESEARCHED_TYPES:
        item = ResearchItem(
            kind=facts.kind, base_ride_type=facts.base_ride_type, slot=slot, flags=0, category=facts.category
        )
        draft.new_research.append(item)


def replace_single(draft: Draft, park: ParkState, wanted: Wanted, candidates: list[Addition]) -> None:
    """Swaps the park's one object of a kind for the selection's, when the selection keeps exactly one other."""
    object_type = candidates[0].object_type
    current = next((item for item in park.slots if item.object_type == object_type), None)
    current_kept = current is not None and wanted.wishes.get(current.identity) == Wish.KEEP
    if len(candidates) > 1 or current_kept:
        for candidate in candidates:
            draft.report.note(Outcome.NOT_REPLACED, candidate.name)
        return
    draft.lists[object_type] = [candidates[0].reference]
    draft.report.note(Outcome.REPLACED, candidates[0].name)


def settle_additions(draft: Draft, park: ParkState, wanted: Wanted) -> None:
    """Adds the kept objects the park lacks, each in the first free slot of its kind."""
    present = {item.identity for item in park.slots}
    singles: dict[ObjectType, list[Addition]] = {}
    for addition in wanted.additions:
        if addition.object_type not in PARK_FILE_TYPES:
            draft.report.skipped += 1
        elif split_by_openrct2(addition.reference):
            draft.report.note(Outcome.OLD_PATH, addition.name)
        elif addition.identity in present:
            draft.report.already_present += 1
        elif OBJECT_LIMITS[addition.object_type] == SINGLE:
            singles.setdefault(addition.object_type, []).append(addition)
        else:
            add_object(draft, addition)
    for candidates in singles.values():
        replace_single(draft, park, wanted, candidates)


def references(item: ResearchItem | None, removed: set[tuple[int, int]]) -> bool:
    return item is not None and (item.kind, item.slot) in removed


def settle_research(draft: Draft, research: Research | None, options: InjectionOptions) -> Research | None:
    """Drops entries of removed rides and themes and files the new ones as invented or still to research."""
    if research is None:
        return None
    kinds = {ObjectType.RIDE: 1, ObjectType.SCENERY_GROUP: 0}
    removed = {(kinds[object_type], slot) for object_type, slot in draft.removed if object_type in kinds}
    added = tuple(draft.new_research)
    invented = tuple(item for item in research.invented if (item.kind, item.slot) not in removed)
    uninvented = tuple(item for item in research.uninvented if (item.kind, item.slot) not in removed)
    return Research(
        status=research.status,
        last_item=None if references(research.last_item, removed) else research.last_item,
        next_item=None if references(research.next_item, removed) else research.next_item,
        uninvented=uninvented + (added if options.new_rides == NewRides.RESEARCH else ()),
        invented=invented + (added if options.new_rides == NewRides.AVAILABLE else ()),
    )


def plan_injection(park: ParkState, wanted: Wanted, options: InjectionOptions) -> InjectionPlan:
    """Works out how to bring a park in line with a selection without disturbing anything the park uses.

    Slots keep their positions: an object in use is never removed or replaced, removed objects leave an empty
    slot, and added objects take the first empty one. Rejected objects that are in use become passive where the
    game has such a state. The park's files are left to the caller; this only decides.
    """
    draft = Draft(
        lists={object_type: list(slots) for object_type, slots in park.object_list.lists.items()},
        restricted=list(park.restricted),
        report=InjectionReport(),
    )
    settle_present(draft, park, wanted, options)
    settle_additions(draft, park, wanted)
    restricted = tuple(entry for entry in draft.restricted if entry not in draft.removed)
    return InjectionPlan(
        object_list=ObjectList(lists={object_type: tuple(slots) for object_type, slots in draft.lists.items()}),
        restricted=restricted,
        research=settle_research(draft, park.research, options),
        report=draft.report,
    )


def apply_plan(container: ParkContainer, plan: InjectionPlan) -> ParkContainer:
    """Writes a plan into a park: its object list, restricted list and research; every other chunk stays as it is.

    A park written without a restricted list gets one only when the plan makes something passive.
    """
    result = container.with_chunk(ChunkId.OBJECTS, write_object_list(plan.object_list))
    if plan.restricted or container.find(ChunkId.RESTRICTED_OBJECTS) is not None:
        result = result.with_chunk(ChunkId.RESTRICTED_OBJECTS, write_restricted(plan.restricted))
    if plan.research is not None:
        result = result.with_chunk(ChunkId.RESEARCH, write_research(plan.research))
    return result
