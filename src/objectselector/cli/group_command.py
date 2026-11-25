from objectselector import messages
from objectselector.catalog.store import CatalogStore
from objectselector.settings.model import Settings
from objectselector.similarity.analysis import run_grouping
from objectselector.similarity.store import SimilarityStore


def run_group_command(settings: Settings) -> int:
    catalog = CatalogStore(settings.cache.catalog_file)
    try:
        summary = run_grouping(catalog, SimilarityStore(catalog.connection))
    finally:
        catalog.close()
    print(messages.GROUP_REPORT.format(**summary.model_dump()))
    return 0
