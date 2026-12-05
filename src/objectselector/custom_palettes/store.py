import sqlite3
import threading
from pathlib import Path
from typing import Final

from objectselector.custom_palettes.keys import token_of_key
from objectselector.custom_palettes.model import CustomPalette
from objectselector.custom_palettes.recipe import PaletteRecipe
from objectselector.database import open_database
from objectselector.errors import CustomPaletteExistsError, UnknownCustomPaletteError
from objectselector.graphics.water_palettes import WaterPalettes

SCHEMA: Final = """
CREATE TABLE IF NOT EXISTS custom_palettes (
    token TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    start_name TEXT NOT NULL,
    start TEXT NOT NULL,
    recipe TEXT NOT NULL
);
"""
COLUMNS: Final = "token, name, start_name, start, recipe"


def palette_from_row(row: tuple[str, str, str, str, str]) -> CustomPalette:
    token, name, start_name, start, recipe = row
    return CustomPalette(
        token=token,
        name=name,
        start_name=start_name,
        start=WaterPalettes.model_validate_json(start),
        recipe=PaletteRecipe.model_validate_json(recipe),
    )


class CustomPaletteStore:
    """The palettes the user made, kept with the user's own work, apart from the rebuildable catalog.

    The start palette and the recipe are stored as JSON, so a palette is complete without the catalog. The web server
    calls the store from several threads at once, so every method takes the store's lock.
    """

    def __init__(self, database: Path) -> None:
        self.lock = threading.RLock()
        self.connection = open_database(database, SCHEMA)

    def palettes(self) -> list[CustomPalette]:
        """Every palette of yours, by name."""
        with self.lock:
            rows = self.connection.execute(
                f"SELECT {COLUMNS} FROM custom_palettes ORDER BY name COLLATE NOCASE"
            ).fetchall()
        return [palette_from_row(row) for row in rows]

    def palette(self, key: str) -> CustomPalette:
        """Raises:
        UnknownCustomPaletteError: the key names no palette of yours.
        """
        token = token_of_key(key)
        with self.lock:
            row = (
                self.connection.execute(f"SELECT {COLUMNS} FROM custom_palettes WHERE token = ?", (token,)).fetchone()
                if token is not None
                else None
            )
        if row is None:
            raise UnknownCustomPaletteError(key)
        return palette_from_row(row)

    def create(self, palette: CustomPalette) -> CustomPalette:
        """Saves a new palette, as a fresh one or one taken over from an exported file.

        Raises:
            CustomPaletteExistsError: a palette of yours already has the name.
        """
        try:
            with self.lock, self.connection:
                self.connection.execute(
                    f"INSERT INTO custom_palettes ({COLUMNS}) VALUES (?, ?, ?, ?, ?)",
                    (
                        palette.token,
                        palette.name,
                        palette.start_name,
                        palette.start.model_dump_json(),
                        palette.recipe.model_dump_json(),
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise CustomPaletteExistsError(palette.name) from error
        return palette

    def rename(self, key: str, name: str) -> CustomPalette:
        """Raises:
        UnknownCustomPaletteError: the key names no palette of yours.
        CustomPaletteExistsError: another palette of yours already has the name.
        """
        palette = self.palette(key)
        try:
            with self.lock, self.connection:
                self.connection.execute("UPDATE custom_palettes SET name = ? WHERE token = ?", (name, palette.token))
        except sqlite3.IntegrityError as error:
            raise CustomPaletteExistsError(name) from error
        return self.palette(key)

    def save_recipe(self, key: str, recipe: PaletteRecipe) -> CustomPalette:
        palette = self.palette(key)
        with self.lock, self.connection:
            self.connection.execute(
                "UPDATE custom_palettes SET recipe = ? WHERE token = ?", (recipe.model_dump_json(), palette.token)
            )
        return self.palette(key)

    def delete(self, key: str) -> None:
        palette = self.palette(key)
        with self.lock, self.connection:
            self.connection.execute("DELETE FROM custom_palettes WHERE token = ?", (palette.token,))

    def close(self) -> None:
        with self.lock:
            self.connection.close()
