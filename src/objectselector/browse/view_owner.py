from collections.abc import Callable
from typing import Protocol

from objectselector.browse.view import CatalogView


class ViewOwner(Protocol):
    """Holds the view the editor serves and swaps it for a reshaped copy together with a store write."""

    @property
    def view(self) -> CatalogView: ...

    def reshape[Result](self, write: Callable[[], Result], change: Callable[[CatalogView], CatalogView]) -> Result: ...
