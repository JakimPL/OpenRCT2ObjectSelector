import logging
from collections import Counter
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.catalog.store import CatalogStore
from objectselector.similarity.grouping import ObjectGroups, build_groups
from objectselector.similarity.neighbors import find_neighbors
from objectselector.similarity.store import SimilarityStore

GROUPING_VERSION: Final = 1

logger = logging.getLogger(__name__)


class GroupingSummary(BaseModel):
    """How much the grouping collapses the catalog."""

    model_config = ConfigDict(frozen=True)

    objects: int
    duplicate_groups: int
    redundant_copies: int
    variant_groups: int
    variant_members: int
    families: int
    with_neighbors: int


def shared_groups(assignment: list[str]) -> tuple[int, int]:
    """Counts groups with more than one member, and how many members those groups have beyond the first."""
    sizes = Counter(assignment)
    shared = [size for size in sizes.values() if size > 1]
    return len(shared), sum(shared) - len(shared)


def summarize(groups: dict[str, ObjectGroups], with_neighbors: int) -> GroupingSummary:
    duplicate_groups, redundant = shared_groups([item.duplicate for item in groups.values()])
    representatives = {item.duplicate: item.variant for item in groups.values()}
    variant_groups, variant_members = shared_groups(list(representatives.values()))
    families = {item.family for item in groups.values() if item.family is not None}
    return GroupingSummary(
        objects=len(groups),
        duplicate_groups=duplicate_groups,
        redundant_copies=redundant,
        variant_groups=variant_groups,
        variant_members=variant_members,
        families=len(families),
        with_neighbors=with_neighbors,
    )


def grouping_source(catalog: CatalogStore) -> str:
    """Names the catalog state a grouping is built from. Raising ``GROUPING_VERSION`` makes every catalog regroup."""
    return f"{GROUPING_VERSION}:{catalog.contents_digest()}"


def grouping_current(catalog: CatalogStore, similarity: SimilarityStore) -> bool:
    return similarity.grouped_source() == grouping_source(catalog)


def run_grouping(catalog: CatalogStore, similarity: SimilarityStore) -> GroupingSummary:
    logger.info("Loading records and fingerprints")
    records = {record.path: record for record in catalog.records()}
    fingerprints = catalog.fingerprints()
    logger.info("Grouping duplicates, color variants and families")
    groups = build_groups(records, fingerprints)
    variant_heads = {item.variant for item in groups.values()}
    candidates = {path: object_type for path in variant_heads if (object_type := records[path].object_type) is not None}
    logger.info("Comparing %d variant groups for look-alikes", len(candidates))
    neighbors = find_neighbors(candidates, fingerprints)
    similarity.replace(groups, neighbors)
    return summarize(groups, len(neighbors))
