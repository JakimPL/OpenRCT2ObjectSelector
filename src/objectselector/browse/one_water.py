from objectselector.browse.view import CatalogView
from objectselector.decisions.model import Decision
from objectselector.objects.types import ObjectType


def with_one_water(
    view: CatalogView, current: dict[str, Decision], changes: dict[str, Decision | None]
) -> dict[str, Decision | None]:
    """Extends ``changes`` so a park keeps one palette: keeping a water object sets every other kept one undecided.

    A park holds a single water object, which sets the colors of the whole park, so keeping one is a switch. The rule
    applies when the change keeps exactly one water object; changes that keep several are left as they are and end
    in the usual over-the-limit warning.
    """
    kept_waters = [
        key
        for key, decision in changes.items()
        if decision == Decision.KEEP and view.object(key).object_type == ObjectType.WATER
    ]
    if len(kept_waters) != 1:
        return changes
    switched = {
        key: None
        for key, decision in current.items()
        if decision == Decision.KEEP
        and key not in changes
        and key in view.objects
        and view.objects[key].object_type == ObjectType.WATER
    }
    return changes | switched
