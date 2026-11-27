from objectselector.catalog.indexer import run_index
from objectselector.catalog.store import CatalogStore
from objectselector.settings.model import Settings


def test_contents_digest_follows_the_object_files(settings: Settings) -> None:
    store = CatalogStore(settings.cache.catalog_file)
    empty = store.contents_digest()
    run_index(settings, store, workers=1)
    indexed = store.contents_digest()
    run_index(settings, store, workers=1)
    assert store.contents_digest() == indexed != empty
    (settings.openrct2.object_directory / "TREE1.DAT").unlink()
    run_index(settings, store, workers=1)
    assert store.contents_digest() not in {indexed, empty}
    store.close()
