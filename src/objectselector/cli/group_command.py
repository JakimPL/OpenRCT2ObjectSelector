from objectselector import messages
from objectselector.catalog.store import CatalogStore
from objectselector.settings.model import Settings
from objectselector.similarity.analysis import grouping_current, grouping_source, run_grouping
from objectselector.similarity.store import SimilarityStore
from objectselector.themes.analysis import run_theme_analysis
from objectselector.themes.store import ThemeStore


def run_group_command(settings: Settings, *, only_when_changed: bool) -> int:
    """Groups the catalog and matches themes with their objects.

    With ``only_when_changed``, a catalog that is the same as at the last grouping keeps its stored groups, which
    saves most of the time a start takes.
    """
    catalog = CatalogStore(settings.cache.catalog_file)
    try:
        similarity = SimilarityStore(catalog.connection)
        if only_when_changed and grouping_current(catalog, similarity):
            print(messages.GROUPING_CURRENT, flush=True)
            return 0
        source = grouping_source(catalog)
        summary = run_grouping(catalog, similarity)
        themes = run_theme_analysis(catalog, similarity, ThemeStore(catalog.connection))
        similarity.set_grouped_source(source)
    finally:
        catalog.close()
    print(messages.GROUP_REPORT.format(**summary.model_dump(), themes=themes))
    return 0
