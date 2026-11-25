import io
from pathlib import Path

import numpy as np
from PIL import Image

from objectselector.catalog.indexer import run_index
from objectselector.catalog.record import LoadStatus
from objectselector.catalog.store import CatalogStore
from objectselector.catalog.thumbnails import thumbnail_png
from objectselector.catalog.views import decode_views, encode_views
from objectselector.graphics.sprite import Sprite, empty_sprite
from objectselector.settings.model import Settings


class TestIndexScenario:
    """Indexes a folder, then indexes again after files change."""

    def test_first_run_reads_every_file(self, settings: Settings) -> None:
        store = CatalogStore(settings.cache.catalog_file)
        summary = run_index(settings, store, workers=1)
        assert (summary.total, summary.indexed, summary.unchanged) == (4, 4, 0)
        records = {Path(record.path).name: record for record in store.records()}
        assert records["BROKEN.DAT"].status == LoadStatus.BROKEN
        assert store.thumbnail(records["TREE1.DAT"].path) is not None
        assert store.thumbnail(records["BROKEN.DAT"].path) is None
        store.close()

    def test_second_run_skips_unchanged_and_drops_removed(self, settings: Settings) -> None:
        store = CatalogStore(settings.cache.catalog_file)
        run_index(settings, store, workers=1)
        (settings.openrct2.object_directory / "pack" / "BROKEN.DAT").unlink()
        summary = run_index(settings, store, workers=1)
        assert (summary.indexed, summary.unchanged, summary.removed) == (0, 3, 1)
        assert store.count() == 3
        store.close()


def test_views_round_trip() -> None:
    views = (
        Sprite(pixels=np.array([[1, 2], [3, 4]], dtype=np.uint8), x_offset=-5, y_offset=7),
        empty_sprite(),
    )
    decoded = decode_views(encode_views(views))
    assert len(decoded) == 2
    np.testing.assert_array_equal(decoded[0].pixels, views[0].pixels)
    assert (decoded[0].x_offset, decoded[0].y_offset) == (-5, 7)
    assert decoded[1].is_empty


def test_thumbnail_uses_first_visible_view() -> None:
    visible = Sprite(pixels=np.array([[243, 0, 20]], dtype=np.uint8), x_offset=0, y_offset=0)
    png = thumbnail_png((empty_sprite(), visible))
    assert png is not None
    image = Image.open(io.BytesIO(png))
    assert image.size == (3, 1)
    assert thumbnail_png((empty_sprite(),)) is None
