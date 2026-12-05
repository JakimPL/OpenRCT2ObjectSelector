from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from objectselector.browse.view import CatalogView, CustomThemeEntry
from objectselector.catalog.thumbnails import PREVIEW_TABLE
from objectselector.custom_themes.keys import GROUP_VERSION, group_identifier
from objectselector.formats.parkobj.entries import group_entry
from objectselector.formats.parkobj.manifest import (
    CUSTOM_SOURCE_GAME,
    MARKER_FORMAT,
    NAME_STRING,
    SELECTOR_AUTHOR,
    WRITTEN_LOCALE,
    SelectorMarker,
    WrittenManifest,
)
from objectselector.formats.parkobj.writer import write_park_object
from objectselector.graphics.gx import write_gx
from objectselector.graphics.render import apply_remap
from objectselector.graphics.sprite import Sprite
from objectselector.graphics.tab_icon import tab_images

GROUP_PRIORITY: Final = 40
IMAGES_NAME: Final = "images.dat"
IMAGES_REFERENCE: Final = f"$LGX:{IMAGES_NAME}[0..1]"


class SceneryGroupProperties(BaseModel):
    model_config = ConfigDict(frozen=True)

    entries: tuple[str, ...]
    priority: int


class SceneryGroupManifest(WrittenManifest):
    """The ``object.json`` of the scenery group exported for a theme of yours."""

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
        authors=(SELECTOR_AUTHOR,),
        version=GROUP_VERSION,
        source_game=CUSTOM_SOURCE_GAME,
        object_type="scenery_group",
        properties=SceneryGroupProperties(
            entries=tuple(group_entry(view.objects[member].reference) for member in theme.members),
            priority=GROUP_PRIORITY,
        ),
        images=(IMAGES_REFERENCE,),
        strings={NAME_STRING: {WRITTEN_LOCALE: theme.name}},
        selector=SelectorMarker(
            format=MARKER_FORMAT, theme=theme.token, icon=group_entry(icon) if icon is not None else None
        ),
    )


def group_file(theme: CustomThemeEntry, view: CatalogView, picture: Sprite | None) -> bytes:
    """The ``.parkobj`` that shows the theme as a tab in the game, with ``picture`` on the tab.

    The picture takes the fixed colors previews use, so only the tab's frame follows the window color.
    """
    fixed = apply_remap(picture, PREVIEW_TABLE) if picture is not None else None
    manifest = group_manifest(theme, view).model_dump_json(indent=2).encode("utf-8")
    return write_park_object(manifest, {IMAGES_NAME: write_gx(tab_images(fixed))})
