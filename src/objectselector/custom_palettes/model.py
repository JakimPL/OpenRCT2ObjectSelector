from pydantic import BaseModel, ConfigDict

from objectselector.custom_palettes.keys import palette_key
from objectselector.custom_palettes.mixing import resolve
from objectselector.custom_palettes.recipe import PaletteRecipe
from objectselector.graphics.water_palettes import WaterPalettes


class CustomPalette(BaseModel):
    """A palette the user made, shared by every selection.

    It keeps a copy of the palette it started from, under ``start_name``, so it stays editable even when that
    object leaves the library; ``recipe`` holds every edit on top of it.
    """

    model_config = ConfigDict(frozen=True)

    token: str
    name: str
    start_name: str
    start: WaterPalettes
    recipe: PaletteRecipe

    @property
    def key(self) -> str:
        return palette_key(self.token)

    @property
    def palettes(self) -> WaterPalettes:
        """The finished colors the game gets for this palette."""
        return resolve(self.start, self.recipe)
