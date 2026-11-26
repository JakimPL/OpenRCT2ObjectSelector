from collections import Counter

from objectselector.browse.states import SelectionState
from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.decisions.model import Decision, State
from objectselector.objects.reference import ObjectReference
from objectselector.objects.types import ObjectType


def selected_references(view: CatalogView, state: SelectionState) -> list[ObjectReference]:
    """Objects a park built from this selection loads: every kept object, plus the group object of each kept theme.

    Group objects come only from kept themes; a scenery group's own object state plays no part, so its tab appears
    exactly when the theme is kept.
    """
    references = [
        entry.reference
        for key, entry in view.objects.items()
        if entry.object_type != ObjectType.SCENERY_GROUP and state.objects[key].state == State.KEEP
    ]
    references += [
        view.themes[key].object.reference
        for key, decision in state.themes.items()
        if decision == Decision.KEEP and key in view.themes
    ]
    return references


def kept_counts(view: CatalogView, state: SelectionState) -> Counter[ObjectType]:
    return Counter(reference.object_type for reference in selected_references(view, state))


def kept_in_other_themes(entry: ObjectEntry, state: SelectionState, theme: str) -> int:
    """How many kept themes contain this object besides ``theme``, the one under review."""
    return sum(1 for other in entry.themes if other != theme and state.themes.get(other) == Decision.KEEP)
