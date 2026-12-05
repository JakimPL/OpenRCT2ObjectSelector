from objectselector import messages
from objectselector.browse.service import EditorService
from objectselector.browse.view import load_view
from objectselector.catalog.store import CatalogStore
from objectselector.custom_palettes.linking import with_custom_palettes
from objectselector.custom_themes.linking import with_custom_themes
from objectselector.library.pruning import pruned, still_removed
from objectselector.server.app import AppContext
from objectselector.server.fonts import FontProvider
from objectselector.server.images import ImageProvider
from objectselector.server.live import LiveHub
from objectselector.server.ride_colors import RideColorProvider
from objectselector.settings.model import Settings
from objectselector.user_data import UserData


def open_context(settings: Settings, catalog: CatalogStore, data: UserData, live: LiveHub) -> AppContext:
    """Loads the catalog without the objects taken out of the library, adds the themes and palettes of yours, and makes sure
    there is a selection to work on."""
    if not data.decisions.selections():
        data.decisions.create(messages.DEFAULT_SELECTION_NAME)
    loaded = load_view(catalog)
    view = with_custom_palettes(
        with_custom_themes(
            pruned(loaded, still_removed(data.library.removals()) & loaded.objects.keys()), data.custom_themes.themes()
        ),
        data.custom_palettes.palettes(),
    )
    images = ImageProvider(catalog, view.files)
    service = EditorService(view, data, settings.openrct2, live, images)
    return AppContext(
        service=service,
        images=images,
        fonts=FontProvider(settings.openrct2.fonts_file),
        ride_colors=RideColorProvider(settings.openrct2.palettes_file),
        live=live,
    )
