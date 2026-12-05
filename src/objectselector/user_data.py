from dataclasses import dataclass

from objectselector.custom_palettes.store import CustomPaletteStore
from objectselector.custom_themes.store import CustomThemeStore
from objectselector.decisions.store import DecisionStore
from objectselector.library.store import LibraryStore
from objectselector.paths import DataLayout


@dataclass(frozen=True)
class UserData:
    """The stores that hold the user's own work: selections with their decisions, objects taken out of the
    library, and the themes and palettes of yours. They live in the data folder, apart from the cache, so they outlast a
    catalog rebuild.
    """

    decisions: DecisionStore
    library: LibraryStore
    custom_themes: CustomThemeStore
    custom_palettes: CustomPaletteStore

    @classmethod
    def open(cls, layout: DataLayout) -> "UserData":
        return cls(
            decisions=DecisionStore(layout.selections_file),
            library=LibraryStore(layout.library_file),
            custom_themes=CustomThemeStore(layout.custom_themes_file),
            custom_palettes=CustomPaletteStore(layout.custom_palettes_file),
        )

    def close(self) -> None:
        self.custom_palettes.close()
        self.custom_themes.close()
        self.library.close()
        self.decisions.close()
