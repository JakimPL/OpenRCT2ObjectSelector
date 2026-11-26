from dataclasses import dataclass

from objectselector.browse.states import SelectionState
from objectselector.browse.view import CatalogView


@dataclass(frozen=True)
class Snapshot:
    """A selection's resolved state together with the catalog view it was resolved from.

    A request reads both from one snapshot, so objects leaving the library mid-request keep the two in step.
    """

    view: CatalogView
    state: SelectionState
