import logging

from objectselector.catalog.store import CatalogStore
from objectselector.similarity.store import SimilarityStore
from objectselector.themes.membership import theme_members
from objectselector.themes.store import ThemeStore

logger = logging.getLogger(__name__)


def run_theme_analysis(catalog: CatalogStore, similarity: SimilarityStore, themes: ThemeStore) -> int:
    """Works out which objects each scenery group holds and returns how many groups hold any."""
    logger.info("Matching scenery groups with their objects")
    records = {record.path: record for record in catalog.records()}
    members = theme_members(records, similarity.groups())
    themes.replace(members)
    return sum(1 for items in members.values() if items)
