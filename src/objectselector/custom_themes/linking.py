from collections import defaultdict
from dataclasses import replace

from objectselector.browse.view import CatalogView, CustomThemeEntry, ObjectEntry, Theme
from objectselector.custom_themes.keys import token_of
from objectselector.custom_themes.model import CustomTheme


def custom_entry(view: CatalogView, theme: CustomTheme) -> CustomThemeEntry:
    """The theme as the view shows it; members missing from the catalog are left out until they come back.

    The icon falls back to the first member in the order they were added, so the theme always has a picture.
    """
    present = [member for member in theme.members if member in view.objects]
    icon = theme.icon if theme.icon in present else next(iter(present), None)
    icon_entry = view.objects[icon] if icon is not None else None
    return CustomThemeEntry(
        key=theme.key,
        token=theme.token,
        name=theme.name,
        members=sorted(present, key=lambda member: view.objects[member].name),
        icon=icon,
        icon_path=icon_entry.path if icon_entry is not None and icon_entry.record.image_count else None,
    )


def relinked(entry: ObjectEntry, custom_themes: list[str]) -> ObjectEntry:
    """The entry with its themes of yours replaced; the same entry when they don't change."""
    themes = [theme for theme in entry.themes if token_of(theme) is None] + custom_themes
    return entry if themes == entry.themes else replace(entry, themes=themes)


def with_custom_themes(view: CatalogView, themes: list[CustomTheme]) -> CatalogView:
    """A copy of the view whose themes of yours are exactly ``themes``.

    Scenery groups stay as they are. The old view is left untouched, for requests still reading it.
    """
    entries = [custom_entry(view, theme) for theme in themes]
    memberships: dict[str, list[str]] = defaultdict(list)
    for entry in entries:
        for member in entry.members:
            memberships[member].append(entry.key)
    groups: dict[str, Theme] = {
        key: theme for key, theme in view.themes.items() if not isinstance(theme, CustomThemeEntry)
    }
    return replace(
        view,
        objects={key: relinked(entry, memberships.get(key, [])) for key, entry in view.objects.items()},
        themes=groups | {entry.key: entry for entry in entries},
    )
