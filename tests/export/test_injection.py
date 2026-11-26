import pytest

from objectselector.export.injection import (
    Addition,
    InjectionOptions,
    KeptPassive,
    NewRides,
    Outcome,
    ParkSlot,
    ParkState,
    ResearchFacts,
    UnusedUndecided,
    UsedUndecided,
    Wanted,
    Wish,
    apply_plan,
    plan_injection,
)
from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.formats.park.container import Chunk, ChunkId, ParkContainer
from objectselector.formats.park.objects_chunk import ObjectList, ObjectSlot, read_object_list, write_object_list
from objectselector.formats.park.research import Research, ResearchItem, read_research, write_research
from objectselector.formats.park.restricted import read_restricted
from objectselector.objects.reference import JsonReference, LegacyReference
from objectselector.objects.types import ObjectType

DEFAULTS = InjectionOptions(
    new_rides=NewRides.AVAILABLE,
    unused_undecided=UnusedUndecided.KEEP,
    used_undecided=UsedUndecided.LEAVE,
    kept_passive=KeptPassive.LEAVE,
)
COASTER_FACTS = ResearchFacts(kind=1, base_ride_type=52, category=2)
THEME_FACTS = ResearchFacts(kind=0, base_ride_type=0, category=6)


def reference(object_type: ObjectType, name: str) -> JsonReference:
    return JsonReference(object_type=object_type, identifier=f"a.{object_type.value}.{name}", version="1.0")


def loaded(object_type: ObjectType, slot: int, name: str, *, in_use: bool = False, passive: bool = False) -> ParkSlot:
    return ParkSlot(object_type=object_type, slot=slot, identity=name, name=name, in_use=in_use, passive=passive)


def kept(object_type: ObjectType, name: str, research: ResearchFacts | None = None) -> Addition:
    return Addition(
        object_type=object_type, identity=name, name=name, reference=reference(object_type, name), research=research
    )


def park(*slots: ParkSlot, research: Research | None = None, holes: dict[ObjectType, int] | None = None) -> ParkState:
    """A park state whose object list holds each given slot, plus empty slots up to the lengths in ``holes``."""
    lengths = dict(holes or {})
    for item in slots:
        lengths[item.object_type] = max(lengths.get(item.object_type, 0), item.slot + 1)
    placed = {(item.object_type, item.slot): item.name for item in slots}
    lists: dict[ObjectType, tuple[ObjectSlot, ...]] = {
        object_type: tuple(
            reference(object_type, placed[(object_type, n)]) if (object_type, n) in placed else None
            for n in range(length)
        )
        for object_type, length in lengths.items()
    }
    restricted = tuple((item.object_type, item.slot) for item in slots if item.passive)
    return ParkState(slots=slots, object_list=ObjectList(lists=lists), restricted=restricted, research=research)


def wishes(additions: tuple[Addition, ...] = (), **named: Wish) -> Wanted:
    return Wanted(wishes={**{item.identity: Wish.KEEP for item in additions}, **named}, additions=additions)


def test_kept_object_missing_from_the_park_takes_the_first_free_slot() -> None:
    state = park(loaded(ObjectType.WALL, 0, "fence"), loaded(ObjectType.WALL, 2, "hedge"))
    plan = plan_injection(state, wishes((kept(ObjectType.WALL, "gate"), kept(ObjectType.WALL, "arch"))), DEFAULTS)
    walls = plan.object_list.lists[ObjectType.WALL]
    assert walls == (
        reference(ObjectType.WALL, "fence"),
        reference(ObjectType.WALL, "gate"),
        reference(ObjectType.WALL, "hedge"),
        reference(ObjectType.WALL, "arch"),
    )
    assert plan.report.of(Outcome.ADDED) == ["gate", "arch"]


def test_objects_the_selection_does_not_keep_are_not_added() -> None:
    state = park(loaded(ObjectType.WALL, 0, "fence"))
    plan = plan_injection(state, wishes(gate=Wish.REJECT, arch=Wish.UNDECIDED), DEFAULTS)
    assert plan.object_list == state.object_list
    assert plan.report.of(Outcome.ADDED) == []


def test_kept_object_already_in_the_park_stays_where_it_is() -> None:
    state = park(loaded(ObjectType.WALL, 3, "fence", in_use=True))
    plan = plan_injection(state, wishes((kept(ObjectType.WALL, "fence"),)), DEFAULTS)
    assert plan.object_list == state.object_list
    assert plan.report.already_present == 1


def test_rejected_object_not_in_use_is_removed_with_its_research_and_restriction() -> None:
    coaster = ResearchItem(kind=1, base_ride_type=52, slot=1, flags=0, category=2)
    other = ResearchItem(kind=1, base_ride_type=4, slot=0, flags=0, category=2)
    research = Research(status=(0,) * 6, last_item=coaster, next_item=other, uninvented=(coaster,), invented=(other,))
    state = park(
        loaded(ObjectType.RIDE, 0, "train", in_use=True),
        loaded(ObjectType.RIDE, 1, "coaster"),
        loaded(ObjectType.WALL, 0, "fence", passive=True),
        research=research,
    )
    plan = plan_injection(state, wishes(coaster=Wish.REJECT, fence=Wish.REJECT), DEFAULTS)
    assert plan.object_list.lists[ObjectType.RIDE][1] is None
    assert plan.object_list.lists[ObjectType.WALL] == (None,)
    assert plan.restricted == ()
    assert plan.research == Research(status=(0,) * 6, last_item=None, next_item=other, uninvented=(), invented=(other,))
    assert plan.report.of(Outcome.REMOVED) == ["coaster", "fence"]


@pytest.mark.parametrize(
    ("choice", "removed"),
    [(UnusedUndecided.KEEP, []), (UnusedUndecided.REMOVE, ["fence"])],
)
def test_undecided_object_not_in_use_follows_its_option(choice: UnusedUndecided, removed: list[str]) -> None:
    state = park(loaded(ObjectType.WALL, 0, "fence"), loaded(ObjectType.WALL, 1, "hedge", in_use=True))
    options = InjectionOptions(
        new_rides=NewRides.AVAILABLE,
        unused_undecided=choice,
        used_undecided=UsedUndecided.LEAVE,
        kept_passive=KeptPassive.LEAVE,
    )
    plan = plan_injection(state, wishes(), options)
    assert plan.report.of(Outcome.REMOVED) == removed
    assert plan.object_list.lists[ObjectType.WALL][1] is not None


def test_rejected_scenery_in_use_becomes_passive_and_stays_loaded() -> None:
    state = park(loaded(ObjectType.SMALL_SCENERY, 4, "tree", in_use=True))
    plan = plan_injection(state, wishes(tree=Wish.REJECT), DEFAULTS)
    assert plan.object_list == state.object_list
    assert plan.restricted == ((ObjectType.SMALL_SCENERY, 4),)
    assert plan.report.of(Outcome.MADE_PASSIVE) == ["tree"]
    assert plan.report.of(Outcome.CONFLICT) == []


def test_rejected_object_in_use_without_a_passive_state_is_a_conflict() -> None:
    state = park(
        loaded(ObjectType.RIDE, 0, "coaster", in_use=True),
        loaded(ObjectType.FOOTPATH_SURFACE, 0, "tarmac", in_use=True),
    )
    plan = plan_injection(state, wishes(coaster=Wish.REJECT, tarmac=Wish.REJECT), DEFAULTS)
    assert plan.object_list == state.object_list
    assert plan.restricted == ()
    assert plan.report.of(Outcome.CONFLICT) == ["coaster", "tarmac"]


@pytest.mark.parametrize(
    ("choice", "passive"),
    [(UsedUndecided.LEAVE, []), (UsedUndecided.PASSIVE, ["tree"])],
)
def test_undecided_object_in_use_follows_its_option(choice: UsedUndecided, passive: list[str]) -> None:
    state = park(
        loaded(ObjectType.SMALL_SCENERY, 0, "tree", in_use=True), loaded(ObjectType.RIDE, 0, "ride", in_use=True)
    )
    options = InjectionOptions(
        new_rides=NewRides.AVAILABLE,
        unused_undecided=UnusedUndecided.REMOVE,
        used_undecided=choice,
        kept_passive=KeptPassive.LEAVE,
    )
    plan = plan_injection(state, wishes(), options)
    assert plan.report.of(Outcome.MADE_PASSIVE) == passive
    assert plan.report.of(Outcome.CONFLICT) == [] and plan.report.of(Outcome.REMOVED) == []


@pytest.mark.parametrize(
    ("choice", "buildable"),
    [(KeptPassive.LEAVE, []), (KeptPassive.BUILDABLE, ["road"])],
)
def test_kept_passive_object_follows_its_option(choice: KeptPassive, buildable: list[str]) -> None:
    state = park(loaded(ObjectType.LARGE_SCENERY, 2, "road", in_use=True, passive=True))
    options = InjectionOptions(
        new_rides=NewRides.AVAILABLE,
        unused_undecided=UnusedUndecided.KEEP,
        used_undecided=UsedUndecided.LEAVE,
        kept_passive=choice,
    )
    plan = plan_injection(state, wishes((kept(ObjectType.LARGE_SCENERY, "road"),)), options)
    assert plan.report.of(Outcome.MADE_BUILDABLE) == buildable
    assert plan.restricted == (() if buildable else ((ObjectType.LARGE_SCENERY, 2),))


@pytest.mark.parametrize("choice", [NewRides.AVAILABLE, NewRides.RESEARCH])
def test_new_rides_and_themes_get_a_research_entry_per_option(choice: NewRides) -> None:
    research = Research(status=(1,) * 6, last_item=None, next_item=None, uninvented=(), invented=())
    state = park(loaded(ObjectType.RIDE, 0, "train", in_use=True), research=research)
    additions = (
        kept(ObjectType.RIDE, "coaster", COASTER_FACTS),
        kept(ObjectType.SCENERY_GROUP, "castle", THEME_FACTS),
        kept(ObjectType.RIDE, "mystery", None),
        kept(ObjectType.WALL, "fence", None),
    )
    options = InjectionOptions(
        new_rides=choice,
        unused_undecided=UnusedUndecided.KEEP,
        used_undecided=UsedUndecided.LEAVE,
        kept_passive=KeptPassive.LEAVE,
    )
    plan = plan_injection(state, wishes(additions), options)
    entries = (
        ResearchItem(kind=1, base_ride_type=52, slot=1, flags=0, category=2),
        ResearchItem(kind=0, base_ride_type=0, slot=0, flags=0, category=6),
    )
    assert plan.research is not None
    assert plan.research.invented == (entries if choice == NewRides.AVAILABLE else ())
    assert plan.research.uninvented == (entries if choice == NewRides.RESEARCH else ())


def test_objects_the_park_needs_are_never_removed() -> None:
    state = park(
        loaded(ObjectType.WATER, 0, "water", in_use=True),
        loaded(ObjectType.PEEP_ANIMATIONS, 0, "guest", in_use=True),
        loaded(ObjectType.STATION, 0, "plain"),
        loaded(ObjectType.STATION, 1, "castle"),
    )
    rejected = wishes(water=Wish.REJECT, guest=Wish.REJECT, plain=Wish.REJECT, castle=Wish.REJECT)
    plan = plan_injection(state, rejected, DEFAULTS)
    assert plan.report.of(Outcome.REMOVED) == ["plain"]
    assert plan.report.of(Outcome.PROTECTED) == ["water", "guest", "castle"]
    assert plan.object_list.lists[ObjectType.STATION] == (None, reference(ObjectType.STATION, "castle"))


def test_single_object_kind_is_replaced_only_by_one_clear_choice() -> None:
    state = park(loaded(ObjectType.WATER, 0, "blue", in_use=True))
    one = plan_injection(state, wishes((kept(ObjectType.WATER, "green"),)), DEFAULTS)
    assert one.object_list.lists[ObjectType.WATER] == (reference(ObjectType.WATER, "green"),)
    assert one.report.of(Outcome.REPLACED) == ["green"]
    several = wishes((kept(ObjectType.WATER, "green"), kept(ObjectType.WATER, "red")))
    assert plan_injection(state, several, DEFAULTS).report.of(Outcome.NOT_REPLACED) == ["green", "red"]
    both = wishes((kept(ObjectType.WATER, "green"), kept(ObjectType.WATER, "blue")))
    kept_own = plan_injection(state, both, DEFAULTS)
    assert kept_own.object_list == state.object_list
    assert kept_own.report.of(Outcome.NOT_REPLACED) == ["green"]


def test_kept_objects_beyond_the_limit_are_reported_and_left_out() -> None:
    state = park(loaded(ObjectType.BANNER, 254, "last"), holes={ObjectType.BANNER: 255})
    filled = tuple(kept(ObjectType.BANNER, f"banner{number}") for number in range(256))
    plan = plan_injection(state, wishes(filled), DEFAULTS)
    assert len(plan.object_list.lists[ObjectType.BANNER]) == 255
    assert len(plan.report.of(Outcome.ADDED)) == 254
    assert plan.report.of(Outcome.OVER_LIMIT) == ["banner254", "banner255"]


def test_kinds_a_park_file_does_not_hold_are_skipped() -> None:
    plan = plan_injection(park(), wishes((kept(ObjectType.AUDIO, "sound"),)), DEFAULTS)
    assert plan.report.skipped == 1
    assert plan.object_list.lists == {}


@pytest.mark.parametrize(("flags", "outcome"), [(0x25, Outcome.OLD_PATH), (0x05, Outcome.ADDED)])
def test_footpaths_of_the_original_games_are_left_out(flags: int, outcome: Outcome) -> None:
    descriptor = LegacyDescriptor(flags=flags, name="FUTRPATH", checksum=1)
    path = Addition(
        object_type=ObjectType.FOOTPATH,
        identity="path",
        name="path",
        reference=LegacyReference(descriptor=descriptor),
        research=None,
    )
    plan = plan_injection(park(), wishes((path,)), DEFAULTS)
    assert plan.report.of(outcome) == ["path"]


def test_keeping_everything_a_park_loads_changes_nothing() -> None:
    research = Research(status=(3,) * 6, last_item=None, next_item=None, uninvented=(), invented=())
    slots = (
        loaded(ObjectType.RIDE, 0, "train", in_use=True),
        loaded(ObjectType.WALL, 1, "fence", passive=True),
        loaded(ObjectType.SCENERY_GROUP, 0, "castle"),
    )
    state = park(*slots, research=research)
    everything = tuple(kept(item.object_type, item.name, COASTER_FACTS) for item in slots)
    plan = plan_injection(state, wishes(everything), DEFAULTS)
    assert (plan.object_list, plan.restricted, plan.research) == (state.object_list, state.restricted, research)


def test_applying_a_plan_rewrites_only_the_object_restricted_and_research_chunks() -> None:
    research = Research(status=(3,) * 6, last_item=None, next_item=None, uninvented=(), invented=())
    state = park(loaded(ObjectType.SMALL_SCENERY, 0, "tree", in_use=True), research=research)
    container = ParkContainer(
        63,
        57,
        (
            Chunk(ChunkId.OBJECTS, write_object_list(state.object_list)),
            Chunk(ChunkId.TILES, b"the map"),
            Chunk(ChunkId.RESEARCH, write_research(research)),
        ),
    )
    additions = (kept(ObjectType.RIDE, "coaster", COASTER_FACTS),)
    plan = plan_injection(state, wishes(additions, tree=Wish.REJECT), DEFAULTS)
    result = apply_plan(container, plan)
    assert result.chunk(ChunkId.TILES) == b"the map"
    assert read_object_list(result.chunk(ChunkId.OBJECTS)) == plan.object_list
    assert read_restricted(result.chunk(ChunkId.RESTRICTED_OBJECTS)) == ((ObjectType.SMALL_SCENERY, 0),)
    assert read_research(result.chunk(ChunkId.RESEARCH)).invented[0].slot == 0
    untouched = apply_plan(container, plan_injection(state, wishes(), DEFAULTS))
    assert untouched == container
