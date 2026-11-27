import pytest

from objectselector.catalog.indexer import run_index
from objectselector.catalog.store import CatalogStore
from objectselector.cli.group_command import run_group_command
from objectselector.settings.model import Settings
from objectselector.similarity.analysis import run_grouping
from objectselector.similarity.grouping import ObjectGroups
from objectselector.similarity.neighbors import Neighbor
from objectselector.similarity.store import SimilarityStore


def test_grouping_stores_results_for_the_catalog(settings: Settings) -> None:
    catalog = CatalogStore(settings.cache.catalog_file)
    run_index(settings, catalog, workers=1)
    similarity = SimilarityStore(catalog.connection)
    summary = run_grouping(catalog, similarity)
    assert summary.objects == 3
    assert set(similarity.groups()) == {record.path for record in catalog.records() if record.object_type is not None}
    catalog.close()


def test_store_round_trips(settings: Settings) -> None:
    catalog = CatalogStore(settings.cache.catalog_file)
    similarity = SimilarityStore(catalog.connection)
    groups = {"a": ObjectGroups(duplicate="a", variant="a", family=None)}
    similarity.replace(groups, {"a": [Neighbor(path="b", distance=3)]})
    assert similarity.groups() == groups
    assert similarity.neighbors("a") == [Neighbor(path="b", distance=3)]
    catalog.close()


def test_grouped_source_round_trips(settings: Settings) -> None:
    catalog = CatalogStore(settings.cache.catalog_file)
    similarity = SimilarityStore(catalog.connection)
    assert similarity.grouped_source() is None
    similarity.set_grouped_source("first")
    similarity.set_grouped_source("second")
    assert similarity.grouped_source() == "second"
    catalog.close()


def test_group_command_reports(settings: Settings, capsys: pytest.CaptureFixture[str]) -> None:
    catalog = CatalogStore(settings.cache.catalog_file)
    run_index(settings, catalog, workers=1)
    catalog.close()
    assert run_group_command(settings, only_when_changed=False) == 0
    assert "Grouped 3 readable objects" in capsys.readouterr().out
