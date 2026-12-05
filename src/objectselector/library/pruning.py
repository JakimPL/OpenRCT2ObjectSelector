from dataclasses import replace
from pathlib import Path

from objectselector.browse.view import CatalogView, CustomThemeEntry, Exported, ObjectEntry, Theme, ThemeEntry
from objectselector.library.model import Removal


def still_removed(removals: list[Removal]) -> set[str]:
    """Keys of removed objects whose files are all still gone; an object the game put back shows up again."""
    return {removal.key for removal in removals if not any(Path(item.path).exists() for item in removal.files)}


def new_heads(sets: dict[str, list[str]], keys: set[str]) -> dict[str, str]:
    """For each color set whose head is removed, the member that leads it from now on."""
    heads: dict[str, str] = {}
    for head, members in sets.items():
        remaining = [member for member in members if member not in keys]
        if head in keys and remaining:
            heads[head] = remaining[0]
    return heads


def pruned_sets(sets: dict[str, list[str]], keys: set[str], heads: dict[str, str]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for head, members in sets.items():
        remaining = [member for member in members if member not in keys]
        if remaining:
            result[heads.get(head, head)] = remaining
    return result


def pruned_entry(entry: ObjectEntry, keys: set[str], heads: dict[str, str]) -> ObjectEntry:
    """The entry itself when nothing about it changes; a copy otherwise, so readers of the old view see no change."""
    themes = [theme for theme in entry.themes if theme not in keys]
    set_key = heads.get(entry.set_key, entry.set_key)
    if themes == entry.themes and set_key == entry.set_key:
        return entry
    return replace(entry, themes=themes, set_key=set_key)


def pruned_neighbors(neighbors_of: dict[str, list[str]], keys: set[str], heads: dict[str, str]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for head, neighbors in neighbors_of.items():
        if head in keys and head not in heads:
            continue
        leader = heads.get(head, head)
        mapped = [heads.get(neighbor, neighbor) for neighbor in neighbors if neighbor not in keys or neighbor in heads]
        result[leader] = [neighbor for neighbor in dict.fromkeys(mapped) if neighbor != leader]
    return result


def pruned_theme(theme: Theme, objects: dict[str, ObjectEntry], keys: set[str]) -> Theme:
    members = [member for member in theme.members if member not in keys]
    match theme:
        case ThemeEntry(key=key):
            return ThemeEntry(key=key, object=objects[key], members=members)
        case CustomThemeEntry():
            return replace(theme, members=members)


def pruned(view: CatalogView, keys: set[str]) -> CatalogView:
    """A copy of the view without the objects in ``keys``.

    Removed themes leave their members' theme lists, removed members leave their themes, and a color set whose
    head is removed is led by its next member. The old view stays as it was, for requests still reading it.
    """
    heads = new_heads(view.sets, keys)
    objects = {key: pruned_entry(entry, keys, heads) for key, entry in view.objects.items() if key not in keys}
    themes = {key: pruned_theme(theme, objects, keys) for key, theme in view.themes.items() if key not in keys}
    groups = {
        key: ThemeEntry(
            key=key, object=objects[key], members=[member for member in group.members if member not in keys]
        )
        for key, group in view.exported.themes.items()
        if key not in keys
    }
    return CatalogView(
        objects=objects,
        sets=pruned_sets(view.sets, keys, heads),
        themes=themes,
        exported=Exported(
            themes=groups,
            palettes={key: entry for key, entry in view.exported.palettes.items() if key not in keys},
        ),
        broken=view.broken,
        records=view.records,
        neighbors_of=pruned_neighbors(view.neighbors_of, keys, heads),
    )
