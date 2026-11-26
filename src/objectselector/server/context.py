from objectselector import messages
from objectselector.browse.service import EditorService
from objectselector.browse.view import load_view
from objectselector.catalog.store import CatalogStore
from objectselector.decisions.store import DecisionStore
from objectselector.server.app import AppContext
from objectselector.server.fonts import FontProvider
from objectselector.server.images import ImageProvider
from objectselector.server.live import LiveHub
from objectselector.settings.model import Settings


def open_context(settings: Settings, catalog: CatalogStore, decisions: DecisionStore, live: LiveHub) -> AppContext:
    """Loads the catalog and makes sure there is a selection to work on."""
    if not decisions.selections():
        decisions.create(messages.DEFAULT_SELECTION_NAME)
    view = load_view(catalog)
    service = EditorService(view, decisions, settings.openrct2, live)
    return AppContext(
        service=service,
        images=ImageProvider(catalog, view.files),
        fonts=FontProvider(settings.openrct2.fonts_file),
        live=live,
    )
