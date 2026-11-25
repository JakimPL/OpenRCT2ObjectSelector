from objectselector import messages
from objectselector.catalog.store import CatalogStore
from objectselector.settings.model import Settings
from objectselector.similarity.analysis import run_grouping
from objectselector.similarity.store import SimilarityStore
from objectselector.themes.analysis import run_theme_analysis
from objectselector.themes.store import ThemeStore


def run_group_command(settings: Settings) -> int:
    catalog = CatalogStore(settings.cache.catalog_file)
    try:
        similarity = SimilarityStore(catalog.connection)
        summary = run_grouping(catalog, similarity)
        themes = run_theme_analysis(catalog, similarity, ThemeStore(catalog.connection))
    finally:
        catalog.close()
    print(messages.GROUP_REPORT.format(**summary.model_dump(), themes=themes))
    return 0
