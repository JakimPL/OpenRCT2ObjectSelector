from objectselector import messages
from objectselector.catalog.indexer import run_index
from objectselector.catalog.store import CatalogStore
from objectselector.settings.model import Settings


def run_index_command(settings: Settings, *, workers: int) -> int:
    store = CatalogStore(settings.cache.catalog_file)
    try:
        summary = run_index(settings, store, workers=workers)
    finally:
        store.close()
    print(
        messages.INDEX_REPORT.format(
            total=summary.total, indexed=summary.indexed, unchanged=summary.unchanged, removed=summary.removed
        )
    )
    return 0
