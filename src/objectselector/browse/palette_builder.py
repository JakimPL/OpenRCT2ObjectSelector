from collections.abc import Callable

from objectselector import messages
from objectselector.browse.changes import ALL_SELECTIONS, Change, ChangeKind, ChangeListener
from objectselector.browse.naming import free_name
from objectselector.browse.view import CatalogView
from objectselector.browse.view_owner import ViewOwner
from objectselector.catalog.details.model import WaterDetails
from objectselector.custom_palettes.keys import token_of_key
from objectselector.custom_palettes.linking import with_custom_palettes
from objectselector.custom_palettes.model import CustomPalette
from objectselector.custom_palettes.recipe import PaletteRecipe, blank_recipe
from objectselector.custom_palettes.store import CustomPaletteStore
from objectselector.decisions.store import DecisionStore
from objectselector.errors import NotAdoptablePaletteError, NotAPaletteError
from objectselector.tokens import new_token


class PaletteBuilder:
    """Makes and changes the palettes of yours, which every selection shares.

    Each change is saved at once and swaps in a view with the palettes linked again, so every page and every
    selection sees the new colors. Changes are reported to the listener for all selections.
    """

    def __init__(
        self, store: CustomPaletteStore, decisions: DecisionStore, owner: ViewOwner, listener: ChangeListener
    ) -> None:
        self.store = store
        self.decisions = decisions
        self.owner = owner
        self.listener = listener

    def linked(self, view: CatalogView) -> CatalogView:
        """The view with the stored palettes of yours linked in."""
        return with_custom_palettes(view, self.store.palettes())

    def saved[Result](self, write: Callable[[], Result]) -> Result:
        return self.owner.reshape(write, self.linked)

    def announce(self, key: str, *, origin: str) -> None:
        change = Change(kind=ChangeKind.CUSTOM_PALETTES, selection=ALL_SELECTIONS, keys=(key,), origin=origin)
        self.listener.changed(change)

    def palettes(self) -> list[CustomPalette]:
        return self.store.palettes()

    def palette(self, key: str) -> CustomPalette:
        return self.store.palette(key)

    def stored(self, key: str) -> CustomPalette | None:
        return next((palette for palette in self.store.palettes() if palette.key == key), None)

    def started(self, key: str, name: str) -> CustomPalette:
        """A new palette that looks like ``key``: a copy of the recipe for a palette of yours, untouched otherwise.

        Raises:
            UnknownObjectError: the view holds no such object.
            NotAPaletteError: the object is no water object, so it carries no palette.
        """
        mine = self.stored(key)
        if mine is not None:
            return mine.model_copy(update={"token": new_token(), "name": name})
        entry = self.owner.view.object(key)
        details = entry.record.details
        if not isinstance(details, WaterDetails):
            raise NotAPaletteError(entry.name)
        return CustomPalette(
            token=new_token(),
            name=name,
            start_name=entry.name,
            start=details.palettes,
            recipe=blank_recipe(details.palettes),
        )

    def create(self, start: str, *, origin: str) -> CustomPalette:
        """Starts a palette of yours from ``start``, named "New palette" with a number when that name is taken."""
        return self.added(self.started(start, self.free_name(messages.NEW_PALETTE_NAME)), origin=origin)

    def copy(self, key: str, *, origin: str) -> CustomPalette:
        """Copies any palette, a built-in one or one of yours, into a new palette of yours named "Copy of …"."""
        name = messages.COPY_PALETTE_NAME.format(name=self.owner.view.object(key).name)
        return self.added(self.started(key, self.free_name(name)), origin=origin)

    def added(self, palette: CustomPalette, *, origin: str) -> CustomPalette:
        created = self.saved(lambda: self.store.create(palette))
        self.announce(created.key, origin=origin)
        return created

    def save_recipe(self, key: str, recipe: PaletteRecipe, *, origin: str) -> CustomPalette:
        saved = self.saved(lambda: self.store.save_recipe(key, recipe))
        self.announce(key, origin=origin)
        return saved

    def delete(self, key: str, *, origin: str) -> None:
        """Deletes the palette and every selection's decision on it."""

        def forget() -> None:
            self.store.delete(key)
            self.decisions.forget_object(key)

        self.saved(forget)
        self.announce(key, origin=origin)

    def rename(self, key: str, name: str, *, origin: str) -> CustomPalette:
        renamed = self.saved(lambda: self.store.rename(key, name))
        self.announce(key, origin=origin)
        return renamed

    def adopt(self, key: str, *, origin: str) -> CustomPalette:
        """Turns a water object exported by the selector, such as one shared by someone else, into a palette of yours.

        The palette keeps the file's token, so it stands in for the file from now on and every selection's decision
        on the file carries over unchanged. A name one of your palettes already has gets a number.

        Raises:
            UnknownObjectError: the view holds no such object.
            NotAdoptablePaletteError: the object wasn't made with the selector, or is a palette of yours already.
        """
        view = self.owner.view
        entry = view.object(key)
        token = token_of_key(key)
        details = entry.record.details
        if token is None or key not in view.exported.palettes or self.stored(key) is not None:
            raise NotAdoptablePaletteError(entry.name)
        if not isinstance(details, WaterDetails):
            raise NotAPaletteError(entry.name)
        palette = CustomPalette(
            token=token,
            name=self.free_name(entry.name),
            start_name=entry.name,
            start=details.palettes,
            recipe=blank_recipe(details.palettes),
        )
        return self.added(palette, origin=origin)

    def free_name(self, name: str) -> str:
        return free_name(name, {palette.name for palette in self.store.palettes()})
