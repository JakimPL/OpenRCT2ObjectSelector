from objectselector.browse.selection import kept_counts, selected_references
from objectselector.browse.states import compute_state
from objectselector.browse.view import CatalogView
from objectselector.decisions.model import Decision, Origin, State
from objectselector.objects.types import ObjectType

CASTLE = "json:a.scenery_group.castle"
GARDEN = "json:a.scenery_group.garden"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"
RIDE = "json:a.ride.coaster"


def test_kept_theme_keeps_members_without_their_own_choice(view: CatalogView) -> None:
    state = compute_state(view, {BLUE: Decision.REJECT}, {CASTLE: Decision.KEEP})
    assert state.objects[RED].state == State.KEEP and state.objects[RED].origin == Origin.THEME
    assert state.objects[BLUE].state == State.REJECT and state.objects[BLUE].origin == Origin.OWN
    assert state.objects[RIDE].state == State.UNDECIDED


def test_shared_member_follows_the_most_permissive_theme(view: CatalogView) -> None:
    state = compute_state(view, {}, {CASTLE: Decision.REJECT, GARDEN: Decision.KEEP})
    assert state.objects[TOWER].state == State.KEEP
    assert state.objects[RED].state == State.REJECT
    only_rejected = compute_state(view, {}, {CASTLE: Decision.REJECT})
    assert only_rejected.objects[TOWER].state == State.UNDECIDED


def test_set_and_theme_summaries(view: CatalogView) -> None:
    state = compute_state(view, {RED: Decision.KEEP, TOWER: Decision.REJECT}, {CASTLE: Decision.REJECT})
    summary = state.summarize_set([RED, BLUE])
    assert summary.state == State.KEEP and summary.mixed
    theme = state.summarize_theme(CASTLE, view.themes[CASTLE].members)
    assert (theme.kept_members, theme.own_choices, theme.partly_kept) == (1, 2, True)
    assert state.counts()[State.REJECT] == 2


def test_export_takes_kept_objects_and_kept_theme_groups(view: CatalogView) -> None:
    state = compute_state(view, {RIDE: Decision.KEEP, BLUE: Decision.REJECT}, {CASTLE: Decision.KEEP})
    keys = sorted(reference.key for reference in selected_references(view, state))
    assert keys == sorted([RIDE, RED, TOWER, CASTLE])
    counts = kept_counts(view, state)
    assert counts[ObjectType.SCENERY_GROUP] == 1 and counts[ObjectType.WALL] == 1
