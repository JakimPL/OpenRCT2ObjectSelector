import operator
from collections.abc import Callable
from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.browse.states import SelectionState
from objectselector.browse.view import CatalogView
from objectselector.decisions.effective import resolve
from objectselector.decisions.model import Decision, State


class Operation(StrEnum):
    UNION = "union"
    INTERSECTION = "intersection"
    DIFFERENCE = "difference"
    SYMMETRIC_DIFFERENCE = "symmetric_difference"


SET_OPERATIONS: Final[dict[Operation, Callable[[set[str], set[str]], set[str]]]] = {
    Operation.UNION: operator.or_,
    Operation.INTERSECTION: operator.and_,
    Operation.DIFFERENCE: operator.sub,
    Operation.SYMMETRIC_DIFFERENCE: operator.xor,
}


class Combination(BaseModel):
    """The decisions of a combined selection: kept themes plus the object choices that make the result exact."""

    model_config = ConfigDict(frozen=True)

    themes: dict[str, Decision]
    objects: dict[str, Decision]


def kept_themes(state: SelectionState) -> set[str]:
    return {key for key, decision in state.themes.items() if decision == Decision.KEEP}


def kept_objects(state: SelectionState) -> set[str]:
    return {key for key, resolution in state.objects.items() if resolution.state == State.KEEP}


def combine(view: CatalogView, first: SelectionState, second: SelectionState, operation: Operation) -> Combination:
    """Applies a set operation to what two selections keep; everything the result doesn't keep is undecided.

    Kept themes follow the operation on each selection's own theme choices, so theme structure carries over. Objects
    then get their own choice only where the result's themes would give the wrong answer: keep where no kept theme
    covers them, and "decide later" where a kept theme would keep an object the result leaves out.
    """
    apply = SET_OPERATIONS[operation]
    themes = dict.fromkeys(apply(kept_themes(first), kept_themes(second)), Decision.KEEP)
    targets = apply(kept_objects(first), kept_objects(second))
    objects: dict[str, Decision] = {}
    for key, entry in view.objects.items():
        inherited = resolve(None, [themes.get(theme) for theme in entry.themes]).state
        wanted = State.KEEP if key in targets else State.UNDECIDED
        if inherited != wanted:
            objects[key] = Decision.KEEP if wanted == State.KEEP else Decision.UNDECIDED
    return Combination(themes=themes, objects=objects)
