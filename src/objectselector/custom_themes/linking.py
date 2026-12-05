from collections import defaultdict
from dataclasses import replace

from objectselector.browse.view import CatalogView, CustomThemeEntry, ObjectEntry, Theme, ThemeEntry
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


def relinked(entry: ObjectEntry, exported: dict[str, ThemeEntry], linked: list[str]) -> ObjectEntry:
    """The entry with its themes of yours and exported groups replaced; the same entry when they don't change."""
    kept = [theme for theme in entry.themes if token_of(theme) is None and theme not in exported]
    themes = kept + linked
    return entry if themes == entry.themes else replace(entry, themes=themes)


def unmatched_exports(view: CatalogView, themes: list[CustomTheme]) -> dict[str, ThemeEntry]:
    """Exported groups whose theme isn't stored here, such as a group shared by someone else."""
    stored = {theme.token for theme in themes}
    return {
        key: group
        for key, group in view.exported.themes.items()
        if group.exported_theme is not None and group.exported_theme.token not in stored
    }


def with_custom_themes(view: CatalogView, themes: list[CustomTheme]) -> CatalogView:
    """A copy of the view whose themes of yours are exactly ``themes``.

    The group exported for a stored theme stands in for it and is left out; an exported group whose theme isn't
    stored is listed like any scenery group. Other groups stay as they are. The old view is left untouched, for
    requests still reading it.
    """
    entries = [custom_entry(view, theme) for theme in themes]
    unmatched = unmatched_exports(view, themes)
    memberships: dict[str, list[str]] = defaultdict(list)
    linked: list[Theme] = [*unmatched.values(), *entries]
    for theme in linked:
        for member in theme.members:
            memberships[member].append(theme.key)
    groups: dict[str, Theme] = {
        key: theme
        for key, theme in view.themes.items()
        if not isinstance(theme, CustomThemeEntry) and key not in view.exported.themes
    }
    return replace(
        view,
        objects={
            key: relinked(entry, view.exported.themes, memberships.get(key, [])) for key, entry in view.objects.items()
        },
        themes=groups | unmatched | {entry.key: entry for entry in entries},
    )
