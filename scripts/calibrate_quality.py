"""Prints, per object type, how the built-in objects measure, so quality limits can sit just above them.

Run after indexing: ``uv run python scripts/calibrate_quality.py``. The limits themselves live in
``objectselector/quality/limits.py``.
"""

import logging
import sys
from collections import defaultdict
from typing import Final

import numpy as np

from objectselector.catalog.record import SourceKind
from objectselector.catalog.store import CatalogStore
from objectselector.cli.arguments import settings_from
from objectselector.cli.parser import build_parser
from objectselector.quality.metrics import ImageMetrics

HIGH_PERCENTILE: Final = 99
LOW_PERCENTILE: Final = 1
MEASURES: Final = ("stray_pixel_rate", "animated_color_rate", "shade_roughness", "speckle_rate")

logger = logging.getLogger(__name__)


def built_in_metrics(store: CatalogStore) -> dict[str, list[ImageMetrics]]:
    reports = store.quality_reports()
    by_type: dict[str, list[ImageMetrics]] = defaultdict(list)
    for record in store.records():
        metrics = reports[record.path].metrics if record.path in reports else None
        if record.source == SourceKind.BUILT_IN and record.object_type is not None and metrics is not None:
            by_type[record.object_type.value].append(metrics)
    return by_type


def describe(name: str, metrics: list[ImageMetrics]) -> str:
    pixels = np.percentile([item.opaque_pixels for item in metrics], LOW_PERCENTILE)
    highs = [
        f"{measure}={np.percentile([getattr(item, measure) for item in metrics], HIGH_PERCENTILE):.3f}"
        for measure in MEASURES
    ]
    return f"{name:18} objects={len(metrics):5} smallest_pixels={pixels:7.0f} " + " ".join(highs)


def main(arguments: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    settings = settings_from(build_parser().parse_args([*arguments, "paths"]))
    store = CatalogStore(settings.cache.catalog_file)
    logger.info("Reading built-in objects from %s", settings.cache.catalog_file)
    for name, metrics in sorted(built_in_metrics(store).items()):
        logger.info(describe(name, metrics))
    store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
