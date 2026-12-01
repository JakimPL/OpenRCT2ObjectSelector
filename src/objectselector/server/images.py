import threading
from functools import lru_cache
from typing import Final

from objectselector.catalog.store import CatalogStore
from objectselector.catalog.thumbnails import first_visible, render_png
from objectselector.catalog.views import decode_views
from objectselector.graphics.sprite import Sprite

RENDER_CACHE_SIZE: Final = 2048


class ImageProvider:
    """Serves thumbnails and rotation views from the catalog database.

    The database connection is shared between request threads, so every read holds a lock.
    """

    def __init__(self, catalog: CatalogStore, files: dict[str, str]) -> None:
        self.catalog = catalog
        self.files = files
        self.lock = threading.Lock()
        self.view_png = lru_cache(maxsize=RENDER_CACHE_SIZE)(self.render_view)

    def thumbnail(self, identifier: str) -> bytes | None:
        path = self.files.get(identifier)
        if path is None:
            return None
        with self.lock:
            return self.catalog.thumbnail(path)

    def picture(self, path: str) -> Sprite | None:
        """The first visible view of an object file, as its thumbnail shows it."""
        with self.lock:
            data = self.catalog.views(path)
        return first_visible(decode_views(data)) if data is not None else None

    def render_view(self, identifier: str, index: int) -> bytes | None:
        path = self.files.get(identifier)
        if path is None:
            return None
        with self.lock:
            data = self.catalog.views(path)
        if data is None:
            return None
        views = decode_views(data)
        if not 0 <= index < len(views) or views[index].is_empty:
            return None
        return render_png(views[index])
