import logging
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Final

from tqdm import tqdm

from objectselector.catalog.discovery import ObjectSource, discover_objects
from objectselector.catalog.extraction import Extraction, extract, stamp_of
from objectselector.catalog.record import FileStamp, ObjectRecord
from objectselector.catalog.store import CatalogStore
from objectselector.catalog.thumbnails import thumbnail_png
from objectselector.catalog.views import comparison_sprites, encode_views
from objectselector.formats.parkobj.sources import ImageSourceLibrary
from objectselector.quality.metrics import measure
from objectselector.quality.report import QualityReport, evaluate
from objectselector.settings.model import Settings
from objectselector.similarity.fingerprints import Fingerprint, fingerprint

INDEX_VERSION: Final = 10
BATCH_SIZE: Final = 500
TASKS_PER_WORKER_CHUNK: Final = 16

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LibraryPaths:
    """Locations each worker process needs to build its own image source library."""

    g1_file: Path
    csg_files: tuple[Path, Path] | None
    legacy_object_directory: Path


@dataclass(frozen=True)
class IndexedObject:
    record: ObjectRecord
    views: bytes | None
    thumbnail: bytes | None
    fingerprint: Fingerprint | None
    quality: QualityReport


@dataclass(frozen=True)
class IndexSummary:
    total: int
    indexed: int
    unchanged: int
    removed: int


@cache
def worker_library(paths: LibraryPaths) -> ImageSourceLibrary:
    return ImageSourceLibrary(
        g1_file=paths.g1_file, csg_files=paths.csg_files, legacy_object_directory=paths.legacy_object_directory
    )


def index_source(source: ObjectSource, paths: LibraryPaths) -> IndexedObject:
    """Runs in a worker process: reads one file and prepares everything the store keeps for it."""
    extraction: Extraction = extract(source, worker_library(paths))
    object_type = extraction.record.object_type
    if not extraction.views or object_type is None:
        return IndexedObject(
            record=extraction.record,
            views=None,
            thumbnail=None,
            fingerprint=None,
            quality=evaluate(extraction.record, None),
        )
    return IndexedObject(
        record=extraction.record,
        views=encode_views(extraction.views),
        thumbnail=thumbnail_png(extraction.views),
        fingerprint=fingerprint(object_type, comparison_sprites(extraction.record.views, extraction.views)),
        quality=evaluate(extraction.record, measure(comparison_sprites(extraction.record.views, extraction.views))),
    )


def library_paths(settings: Settings) -> LibraryPaths:
    return LibraryPaths(
        g1_file=settings.rct2.graphics_file,
        csg_files=settings.rct1.csg_files if settings.rct1 is not None else None,
        legacy_object_directory=settings.rct2.object_data_directory,
    )


def changed_sources(sources: list[ObjectSource], known: dict[str, FileStamp]) -> list[ObjectSource]:
    return [source for source in sources if known.get(str(source.path)) != stamp_of(source)]


def store_results(store: CatalogStore, results: Iterable[IndexedObject], total: int) -> int:
    """Saves results in batches, so an interrupted run keeps everything indexed before the interruption."""
    saved = 0
    progress = tqdm(results, total=total, unit="object", disable=total == 0)
    batch: list[IndexedObject] = []
    for result in progress:
        batch.append(result)
        if len(batch) >= BATCH_SIZE:
            saved += save_batch(store, batch)
            batch = []
    return saved + save_batch(store, batch)


def save_batch(store: CatalogStore, batch: list[IndexedObject]) -> int:
    with store.transaction():
        for item in batch:
            store.save(
                item.record,
                views=item.views,
                thumbnail=item.thumbnail,
                fingerprint=item.fingerprint,
                quality=item.quality,
            )
    return len(batch)


def run_index(settings: Settings, store: CatalogStore, *, workers: int) -> IndexSummary:
    logger.info("Looking for object files")
    sources = discover_objects(
        custom_directory=settings.openrct2.object_directory,
        built_in_directory=settings.openrct2.vanilla_object_directory,
    )
    stored = store.stamps()
    known = stored if store.index_version() == INDEX_VERSION else {}
    present = {str(source.path) for source in sources}
    removed = [path for path in stored if path not in present]
    with store.transaction():
        store.remove(removed)
    pending = changed_sources(sources, known)
    logger.info("Found %d files, %d new or changed, %d gone", len(sources), len(pending), len(removed))
    paths = library_paths(settings)
    with ProcessPoolExecutor(max_workers=workers) as executor:
        results = executor.map(index_source, pending, [paths] * len(pending), chunksize=TASKS_PER_WORKER_CHUNK)
        indexed = store_results(store, results, len(pending))
    with store.transaction():
        store.set_index_version(INDEX_VERSION)
    return IndexSummary(
        total=len(sources), indexed=indexed, unchanged=len(sources) - len(pending), removed=len(removed)
    )
