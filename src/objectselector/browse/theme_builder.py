from collections.abc import Callable
from typing import Protocol

from objectselector.browse.changes import ALL_SELECTIONS, Change, ChangeKind, ChangeListener
from objectselector.browse.listings import is_themeable
from objectselector.browse.view import CatalogView, ThemeEntry
from objectselector.custom_themes.keys import custom_key, new_token
from objectselector.custom_themes.linking import with_custom_themes
from objectselector.custom_themes.model import CustomTheme, MembershipReversal
from objectselector.custom_themes.store import CustomThemeStore
from objectselector.decisions.model import RestoreOutcome
from objectselector.decisions.store import DecisionStore
from objectselector.errors import IconNotMemberError, NotAdoptableError, NotThemeableError
from objectselector.formats.parkobj.entries import group_entry


class ViewOwner(Protocol):
    """Holds the view the editor serves and swaps it for a reshaped copy together with a store write."""

    @property
    def view(self) -> CatalogView: ...

    def reshape[Result](self, write: Callable[[], Result], change: Callable[[CatalogView], CatalogView]) -> Result: ...


class ThemeBuilder:
    """Builds and changes the themes of yours, which every selection shares.

    Each change is saved at once and swaps in a view with the themes linked again, so every page and every
    selection sees it. Changes are reported to the listener for all selections.
    """

    def __init__(
        self, store: CustomThemeStore, decisions: DecisionStore, owner: ViewOwner, listener: ChangeListener
    ) -> None:
        self.store = store
        self.decisions = decisions
        self.owner = owner
        self.listener = listener

    def linked(self, view: CatalogView) -> CatalogView:
        """The view with the stored themes of yours linked in."""
        return with_custom_themes(view, self.store.themes())

    def saved[Result](self, write: Callable[[], Result]) -> Result:
        return self.owner.reshape(write, self.linked)

    def announce(self, key: str, *, origin: str) -> None:
        change = Change(kind=ChangeKind.CUSTOM_THEMES, selection=ALL_SELECTIONS, keys=(key,), origin=origin)
        self.listener.changed(change)

    def themes(self) -> list[CustomTheme]:
        return self.store.themes()

    def create(self, name: str, *, origin: str) -> CustomTheme:
        """Starts an empty theme of yours; every selection sees it, undecided."""
        theme = CustomTheme(token=new_token(), name=name, icon=None, members=())
        created = self.saved(lambda: self.store.create(theme))
        self.announce(created.key, origin=origin)
        return created

    def rename(self, key: str, name: str, *, origin: str) -> CustomTheme:
        renamed = self.saved(lambda: self.store.rename(key, name))
        self.announce(key, origin=origin)
        return renamed

    def delete(self, key: str, *, origin: str) -> None:
        """Deletes the theme and every selection's decision on it; its objects keep their own decisions."""

        def forget() -> None:
            self.store.delete(key)
            for selection in self.decisions.selections():
                self.decisions.set_theme(selection.identifier, key, None)

        self.saved(forget)
        self.announce(key, origin=origin)

    def check_themeable(self, keys: list[str]) -> None:
        """Raises:
        UnknownObjectError: the view holds no such object.
        NotThemeableError: some objects are of a kind no theme can hold; names them all.
        """
        view = self.owner.view
        entries = [view.object(key) for key in keys]
        refused = [entry.name for entry in entries if not is_themeable(entry.object_type, entry.record)]
        if refused:
            raise NotThemeableError(refused)

    def change(self, key: str, changes: dict[str, bool], *, origin: str) -> dict[str, bool]:
        """Adds (``True``) or removes (``False``) objects; returns who was a member before, for undo.

        Raises:
            NotThemeableError: an added object is of a kind no theme can hold; nothing changes.
        """
        self.check_themeable([member for member, wanted in changes.items() if wanted])
        previous = self.saved(lambda: self.store.change_members(key, changes))
        self.announce(key, origin=origin)
        return previous

    def restore(self, key: str, reversals: dict[str, MembershipReversal], *, origin: str) -> RestoreOutcome:
        """Undoes membership changes, keeping the objects someone moved in or out again since."""
        outcome = self.saved(lambda: self.store.restore_members(key, reversals))
        if outcome.restored:
            self.announce(key, origin=origin)
        return outcome

    def set_icon(self, key: str, icon: str | None, *, origin: str) -> CustomTheme:
        """Picks the member whose picture stands for the theme, or ``None`` for the first member.

        Raises:
            IconNotMemberError: ``icon`` is not in the theme.
        """

        def choose() -> CustomTheme:
            if icon is not None and icon not in self.store.theme(key).members:
                raise IconNotMemberError(self.name_of(icon))
            return self.store.set_icon(key, icon)

        changed = self.saved(choose)
        self.announce(key, origin=origin)
        return changed

    def adopt(self, key: str, *, origin: str) -> CustomTheme:
        """Turns a scenery group exported by the selector, such as one shared by someone else, into a theme of yours.

        The theme keeps the group's token, name, objects and tab picture, so the group stands in for it from now on.
        Each selection's decision on the group moves to the theme.

        Raises:
            NotAdoptableError: the group wasn't made with the selector.
        """
        view = self.owner.view
        group = view.theme(key)
        exported = group.exported_theme if isinstance(group, ThemeEntry) else None
        if exported is None:
            raise NotAdoptableError(group.name)
        icon = next(
            (member for member in group.members if group_entry(view.objects[member].reference) == exported.icon), None
        )
        theme = CustomTheme(token=exported.token, name=group.name, icon=icon, members=tuple(group.members))

        def take_over() -> CustomTheme:
            created = self.store.create(theme)
            for selection in self.decisions.selections():
                decision = self.decisions.theme_decisions(selection.identifier).get(key)
                if decision is not None:
                    self.decisions.set_theme(selection.identifier, custom_key(exported.token), decision)
                    self.decisions.set_theme(selection.identifier, key, None)
            return created

        adopted = self.saved(take_over)
        self.announce(adopted.key, origin=origin)
        return adopted

    def name_of(self, key: str) -> str:
        entry = self.owner.view.objects.get(key)
        return entry.name if entry is not None else key
