from typing import Final

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, JsonValue, field_validator

from objectselector.objects.types import ObjectType

NAME_STRING: Final = "name"
PREFERRED_LOCALES: Final = ("en-US", "en-GB")
MARKER_FORMAT: Final = 1
SELECTOR_AUTHOR: Final = "OpenRCT2 Object Selector"
CUSTOM_SOURCE_GAME: Final = "custom"
WRITTEN_LOCALE: Final = "en-GB"


class WrittenManifest(BaseModel):
    """The identity fields that open every ``object.json`` the selector writes; field names follow OpenRCT2."""

    model_config = ConfigDict(frozen=True, serialize_by_alias=True)

    identifier: str = Field(serialization_alias="id")
    authors: tuple[str, ...]
    version: str
    source_game: str = Field(serialization_alias="sourceGame")


class ImageEntry(BaseModel):
    """One image of a JSON object given as an object: a PNG (optionally a cut-out of a sheet) or a ``gx`` reference."""

    model_config = ConfigDict(frozen=True, populate_by_name=True, extra="ignore")

    path: str | None = None
    gx: str | None = None
    x: int | None = None
    y: int | None = None
    source_x: int = Field(default=0, alias="srcX")
    source_y: int = Field(default=0, alias="srcY")
    source_width: int = Field(default=0, alias="srcWidth")
    source_height: int = Field(default=0, alias="srcHeight")
    palette: str | None = None

    @property
    def keeps_palette(self) -> bool:
        return self.palette == "keep"


type ImageSpecification = str | ImageEntry


class SelectorMarker(BaseModel):
    """What marks a scenery group as a theme made in the selector, beyond what the game itself reads.

    ``theme`` is the theme's token, so a file found anywhere matches the stored theme it came from. ``icon`` names the
    member whose picture the tab shows, in the form the group's ``entries`` use.
    """

    model_config = ConfigDict(frozen=True, extra="ignore")

    format: int = MARKER_FORMAT
    theme: str
    icon: str | None = None


class ParkObjectManifest(BaseModel):
    """The parts of ``object.json`` the selector uses; other fields stay available in ``properties``."""

    model_config = ConfigDict(frozen=True, populate_by_name=True, extra="ignore")

    identifier: str = Field(alias="id")
    object_type: ObjectType = Field(alias="objectType")
    version: str | None = None
    authors: tuple[str, ...] = Field(default=(), validation_alias=AliasChoices("authors", "author"))
    source_games: tuple[str, ...] = Field(default=(), validation_alias=AliasChoices("sourceGame", "SourceGame"))
    original_identifier: str | None = Field(default=None, alias="originalId")
    strings: dict[str, dict[str, str]] = Field(default_factory=dict)
    properties: dict[str, JsonValue] = Field(default_factory=dict)
    images: tuple[ImageSpecification, ...] = ()
    selector: SelectorMarker | None = Field(default=None, alias="objectSelector")

    @field_validator("authors", "source_games", "images", mode="before")
    @classmethod
    def wrap_single_value(cls, value: JsonValue) -> JsonValue:
        if value is None:
            return []
        if isinstance(value, (str, dict)):
            return [value]
        return value

    @field_validator("version", mode="before")
    @classmethod
    def stringify_version(cls, value: JsonValue) -> JsonValue:
        if isinstance(value, (int, float)):
            return str(value)
        return value

    @property
    def name(self) -> str | None:
        translations = self.strings.get(NAME_STRING, {})
        for locale in PREFERRED_LOCALES:
            if locale in translations:
                return translations[locale]
        return next(iter(translations.values()), None)

    @property
    def scenery_group(self) -> str | None:
        group = self.properties.get("sceneryGroup")
        return group if isinstance(group, str) else None
