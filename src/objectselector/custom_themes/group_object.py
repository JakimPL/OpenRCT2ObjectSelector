from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from objectselector.browse.view import CatalogView, CustomThemeEntry
from objectselector.catalog.thumbnails import PREVIEW_TABLE
from objectselector.custom_themes.keys import GROUP_VERSION, group_identifier
from objectselector.formats.parkobj.entries import group_entry
from objectselector.formats.parkobj.writer import write_park_object
from objectselector.graphics.gx import write_gx
from objectselector.graphics.render import apply_remap
from objectselector.graphics.sprite import Sprite
from objectselector.graphics.tab_icon import tab_images

GROUP_AUTHOR: Final = "OpenRCT2 Object Selector"
GROUP_SOURCE_GAME: Final = "custom"
GROUP_PRIORITY: Final = 40
GROUP_LOCALE: Final = "en-GB"
IMAGES_NAME: Final = "images.dat"
IMAGES_REFERENCE: Final = f"$LGX:{IMAGES_NAME}[0..1]"
MARKER_FORMAT: Final = 1


class SceneryGroupProperties(BaseModel):
    model_config = ConfigDict(frozen=True)

    entries: tuple[str, ...]
    priority: int


class SelectorMarker(BaseModel):
    """What marks a scenery group as a theme of yours, and what the game itself has no use for.

    ``theme`` is the theme's token, so a file found anywhere matches the stored theme it came from. ``icon`` lists the
    member whose picture the tab shows, in the form ``entries`` uses.
    """

    model_config = ConfigDict(frozen=True)

    format: int
    theme: str
    icon: str | None


class SceneryGroupManifest(BaseModel):
    """The ``object.json`` of the scenery group exported for a theme of yours; field names follow OpenRCT2."""

    model_config = ConfigDict(frozen=True, serialize_by_alias=True)

    identifier: str = Field(serialization_alias="id")
    authors: tuple[str, ...]
    version: str
    source_game: str = Field(serialization_alias="sourceGame")
    object_type: Literal["scenery_group"] = Field(serialization_alias="objectType")
    properties: SceneryGroupProperties
    images: tuple[str, ...]
    strings: dict[str, dict[str, str]]
    selector: SelectorMarker = Field(serialization_alias="objectSelector")


def group_manifest(theme: CustomThemeEntry, view: CatalogView) -> SceneryGroupManifest:
    """Lists every member the catalog holds; DAT objects appear in the ``$DAT:`` form OpenRCT2 reads."""
    icon = view.objects[theme.icon].reference if theme.icon is not None else None
    return SceneryGroupManifest(
        identifier=group_identifier(theme.token),
        authors=(GROUP_AUTHOR,),
        version=GROUP_VERSION,
        source_game=GROUP_SOURCE_GAME,
        object_type="scenery_group",
        properties=SceneryGroupProperties(
            entries=tuple(group_entry(view.objects[member].reference) for member in theme.members),
            priority=GROUP_PRIORITY,
        ),
        images=(IMAGES_REFERENCE,),
        strings={"name": {GROUP_LOCALE: theme.name}},
        selector=SelectorMarker(
            format=MARKER_FORMAT, theme=theme.token, icon=group_entry(icon) if icon is not None else None
        ),
    )


def group_file(theme: CustomThemeEntry, view: CatalogView, picture: Sprite | None) -> bytes:
    """The ``.parkobj`` that shows the theme as a tab in the game, with ``picture`` on the tab.

    The picture takes the fixed colours previews use, so only the tab's frame follows the window colour.
    """
    fixed = apply_remap(picture, PREVIEW_TABLE) if picture is not None else None
    manifest = group_manifest(theme, view).model_dump_json(indent=2).encode("utf-8")
    return write_park_object(manifest, {IMAGES_NAME: write_gx(tab_images(fixed))})
