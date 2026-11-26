from objectselector import messages
from objectselector.browse.service import EditorService
from objectselector.browse.view import load_view
from objectselector.catalog.store import CatalogStore
from objectselector.decisions.store import DecisionStore
from objectselector.library.pruning import pruned, still_removed
from objectselector.library.store import LibraryStore
from objectselector.server.app import AppContext
from objectselector.server.fonts import FontProvider
from objectselector.server.images import ImageProvider
from objectselector.server.live import LiveHub
from objectselector.settings.model import Settings


def open_context(
    settings: Settings, catalog: CatalogStore, decisions: DecisionStore, library: LibraryStore, live: LiveHub
) -> AppContext:
    """Loads the catalog without the objects taken out of the library, and makes sure there is a selection to work on."""
    if not decisions.selections():
        decisions.create(messages.DEFAULT_SELECTION_NAME)
    loaded = load_view(catalog)
    view = pruned(loaded, still_removed(library.removals()) & loaded.objects.keys())
    service = EditorService(view, decisions, settings.openrct2, live, library)
    return AppContext(
        service=service,
        images=ImageProvider(catalog, view.files),
        fonts=FontProvider(settings.openrct2.fonts_file),
        live=live,
    )
