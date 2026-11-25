import pytest

from objectselector.browse.combining import SET_OPERATIONS, Operation, combine, kept_objects, kept_themes
from objectselector.browse.states import SelectionState, compute_state
from objectselector.browse.view import CatalogView
from objectselector.decisions.model import Decision, State

CASTLE = "json:a.scenery_group.castle"
GARDEN = "json:a.scenery_group.garden"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"
RIDE = "json:a.ride.coaster"


@pytest.fixture
def first(view: CatalogView) -> SelectionState:
    """Keeps the castle theme but rejects its blue wall."""
    return compute_state(view, {BLUE: Decision.REJECT}, {CASTLE: Decision.KEEP})


@pytest.fixture
def second(view: CatalogView) -> SelectionState:
    """Keeps the garden theme (and so the shared tower) and the coaster."""
    return compute_state(view, {RIDE: Decision.KEEP}, {GARDEN: Decision.KEEP})


@pytest.mark.parametrize("operation", list(Operation))
def test_result_keeps_exactly_what_the_operation_says(
    view: CatalogView, first: SelectionState, second: SelectionState, operation: Operation
) -> None:
    combination = combine(view, first, second, operation)
    result = compute_state(view, combination.objects, combination.themes)
    expected = SET_OPERATIONS[operation](kept_objects(first), kept_objects(second))
    assert kept_objects(result) == expected
    assert all(result.objects[key].state == State.UNDECIDED for key in view.objects.keys() - expected)
    assert kept_themes(result) == SET_OPERATIONS[operation](kept_themes(first), kept_themes(second))


def test_combination_keeps_theme_structure(view: CatalogView, first: SelectionState, second: SelectionState) -> None:
    union = combine(view, first, second, Operation.UNION)
    assert union.themes == {CASTLE: Decision.KEEP, GARDEN: Decision.KEEP}
    assert union.objects == {BLUE: Decision.UNDECIDED, RIDE: Decision.KEEP}
    difference = combine(view, first, second, Operation.DIFFERENCE)
    assert difference.themes == {CASTLE: Decision.KEEP}
    assert difference.objects == {BLUE: Decision.UNDECIDED, TOWER: Decision.UNDECIDED}
