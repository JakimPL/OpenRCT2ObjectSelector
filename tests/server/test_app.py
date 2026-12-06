import base64
import json
import logging
import zipfile
from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from objectselector.catalog.indexer import run_index
from objectselector.catalog.store import CatalogStore
from objectselector.custom_palettes.store import CustomPaletteStore
from objectselector.custom_themes.store import CustomThemeStore
from objectselector.decisions.store import DecisionStore
from objectselector.export.settings import ExportSettings
from objectselector.library.store import LibraryStore
from objectselector.server.app import CLIENT_HEADER, create_app
from objectselector.server.context import open_context
from objectselector.server.live import LiveHub
from objectselector.settings.model import Settings
from objectselector.similarity.analysis import run_grouping
from objectselector.similarity.store import SimilarityStore
from objectselector.themes.analysis import run_theme_analysis
from objectselector.themes.store import ThemeStore
from objectselector.user_data import UserData
from tests.builders import color_map_archive

THEME = "json:rct2.scenery_group.scgtrees"
TREE = "dat:00000001|TREE1   |00000005"
FENCE = "json:a.scenery_wall.fence"
EXPORT = {
    "name": "Mine",
    "park": "landscape/Empty.park",
    "overwrite": False,
    "dry_run": False,
    "new_rides": "available",
    "unused_undecided": "keep",
    "used_undecided": "leave",
    "kept_passive": "leave",
}


def path_key(key: str) -> str:
    return quote(key, safe="")


class TestEditorScenario:
    """Walks through the editor: browse, decide a theme, override an object, export."""

    def test_selections(self, client: TestClient) -> None:
        assert client.get("/api/selections").json() == [{"identifier": 1, "name": "My park"}]
        created = client.post("/api/selections", json={"name": "City"}).json()
        assert client.post("/api/selections", json={"name": "City"}).status_code == 409
        assert client.patch(f"/api/selections/{created['identifier']}", json={"name": "Town"}).json()["name"] == "Town"
        assert client.delete(f"/api/selections/{created['identifier']}").status_code == 204
        assert client.get("/api/selections/99/summary").status_code == 404

    def test_theme_decision_reaches_members_but_not_own_choices(self, client: TestClient) -> None:
        themes = client.get("/api/selections/1/themes").json()
        assert themes["total"] == 1
        card = themes["items"][0]
        assert (card["key"], card["members"]) == (THEME, 2)
        client.put(
            f"/api/selections/1/objects/{path_key(FENCE)}/decision", json={"decision": "reject", "all_colors": False}
        )
        result = client.put(f"/api/selections/1/themes/{path_key(THEME)}/decision", json={"decision": "keep"}).json()
        decided = result["theme"]
        assert (decided["decision"], decided["kept_members"], decided["own_choices"]) == ("keep", 1, 1)
        assert result["previous"] is None
        later = {"decision": "undecided"}
        assert client.put(f"/api/selections/1/themes/{path_key(THEME)}/decision", json=later).status_code == 422
        detail = client.get(f"/api/selections/1/themes/{path_key(THEME)}").json()
        states = {member["key"]: (member["state"], member["origin"]) for member in detail["members"]}
        assert [member["other_kept_themes"] for member in detail["members"]] == [0, 0]
        assert states == {TREE: ("keep", "theme"), FENCE: ("reject", "own")}

    def test_objects_list_and_detail(self, client: TestClient) -> None:
        page = client.get("/api/selections/1/objects", params={"listing": "scenery_small"}).json()
        assert [item["key"] for item in page["items"]] == [TREE]
        detail = client.get(f"/api/selections/1/objects/{path_key(TREE)}").json()
        assert detail["themes"][0]["key"] == THEME
        assert len(detail["views"]) == 4
        assert detail["files"][0]["used"]
        assert detail["same_look"] == []
        assert detail["themeable"]
        summary = client.get("/api/selections/1/summary").json()
        assert [(item["listing"], item["group"], item["objects"]) for item in summary["listings"]] == [
            ("scenery_small", "scenery", 1),
            ("scenery_wall", "scenery", 1),
        ]
        assert client.get("/api/rides").json() == {"categories": [], "ride_types": [], "shop_items": []}
        assert "Small scenery" in detail["description"]
        cleared = client.put(
            f"/api/selections/1/objects/{path_key(TREE)}/decision", json={"decision": None, "all_colors": True}
        ).json()
        assert cleared["detail"]["state"] == "undecided"
        assert cleared["previous"] == {TREE: None}
        assert client.get(f"/api/selections/1/objects/{path_key('json:missing')}").status_code == 404

    def test_decisions_can_be_undone(self, client: TestClient) -> None:
        url = f"/api/selections/1/objects/{path_key(TREE)}/decision"
        client.put(url, json={"decision": "keep", "all_colors": False})
        changed = client.put(url, json={"decision": "undecided", "all_colors": False}).json()
        assert changed["detail"]["origin"] == "own" and changed["detail"]["state"] == "undecided"
        reversal = {"restore": changed["previous"][TREE], "expected": "undecided"}
        undone = client.post("/api/selections/1/objects/restore", json={"reversals": {TREE: reversal}}).json()
        assert undone == {"restored": [TREE], "skipped": []}
        assert client.get(f"/api/selections/1/objects/{path_key(TREE)}").json()["own"] == "keep"
        again = client.post("/api/selections/1/objects/restore", json={"reversals": {TREE: reversal}}).json()
        assert again == {"restored": [], "skipped": [TREE]}
        missing = {"reversals": {"json:missing": reversal}}
        assert client.post("/api/selections/1/objects/restore", json=missing).status_code == 404

    def test_theme_decisions_can_be_undone(self, client: TestClient) -> None:
        url = f"/api/selections/1/themes/{path_key(THEME)}"
        decided = client.put(f"{url}/decision", json={"decision": "keep"}).json()
        undo = {"reversals": {THEME: {"restore": decided["previous"], "expected": "keep"}}}
        restore = "/api/selections/1/themes/restore"
        assert client.post(restore, json=undo).json() == {"restored": [THEME], "skipped": []}
        assert client.get(url).json()["theme"]["decision"] is None
        later = {"reversals": {THEME: {"restore": "undecided", "expected": None}}}
        assert client.post(restore, json=later).status_code == 422

    def test_several_objects_are_decided_at_once(self, client: TestClient) -> None:
        url = "/api/selections/1/objects/decisions"
        result = client.post(url, json={"keys": [TREE, FENCE], "decision": "reject", "all_colors": False}).json()
        assert result == {"previous": {TREE: None, FENCE: None}}
        for key in (TREE, FENCE):
            assert client.get(f"/api/selections/1/objects/{path_key(key)}").json()["own"] == "reject"
        again = client.post(url, json={"keys": [TREE, FENCE], "decision": None, "all_colors": True}).json()
        assert again == {"previous": {TREE: "reject", FENCE: "reject"}}
        assert client.post(url, json={"keys": [], "decision": "keep", "all_colors": False}).status_code == 422
        missing = {"keys": [TREE, "json:missing"], "decision": "keep", "all_colors": False}
        assert client.post(url, json=missing).status_code == 404
        assert client.get(f"/api/selections/1/objects/{path_key(TREE)}").json()["own"] is None

    def test_several_themes_are_decided_at_once(self, client: TestClient) -> None:
        url = "/api/selections/1/themes/decisions"
        assert client.post(url, json={"keys": [THEME], "decision": "keep"}).json() == {"previous": {THEME: None}}
        assert client.get(f"/api/selections/1/themes/{path_key(THEME)}").json()["theme"]["decision"] == "keep"
        assert client.post(url, json={"keys": [THEME], "decision": "undecided"}).status_code == 422
        assert client.post(url, json={"keys": ["json:missing"], "decision": "keep"}).status_code == 404

    def test_changes_need_to_name_their_editor_page(self, client: TestClient) -> None:
        response = client.post("/api/selections", json={"name": "City"}, headers={CLIENT_HEADER: ""})
        assert response.status_code == 422
        del client.headers[CLIENT_HEADER]
        assert client.post("/api/selections", json={"name": "Town"}).status_code == 422

    def test_images(self, client: TestClient) -> None:
        detail = client.get(f"/api/selections/1/objects/{path_key(TREE)}").json()
        thumbnail = client.get(
            client.get("/api/selections/1/objects", params={"listing": "scenery_small"}).json()["items"][0]["thumbnail"]
        )
        assert thumbnail.headers["content-type"] == "image/png"
        assert client.get(detail["views"][1]["url"]).status_code == 200
        assert client.get(detail["views"][0]["url"].replace("/views/0", "/views/9")).status_code == 404
        assert client.get("/api/files/unknown/thumbnail").status_code == 404
        assert client.get("/api/files/unknown/views/0").status_code == 404

    def test_summary_and_export(self, client: TestClient, settings: Settings) -> None:
        client.put(f"/api/selections/1/themes/{path_key(THEME)}/decision", json={"decision": "keep"})
        summary = client.get("/api/selections/1/summary").json()
        assert (summary["themes"], summary["decided_themes"], summary["damaged_files"]) == (1, 1, 1)
        body = EXPORT | {"name": "Mine"}
        preview = client.post("/api/selections/1/export", json=body | {"dry_run": True}).json()
        assert (preview["written"], preview["exists"], len(preview["outcomes"]["added"])) == (False, False, 3)
        assert not (settings.openrct2.landscape_directory / "Mine.park").exists()
        result = client.post("/api/selections/1/export", json=body).json()
        assert result["written"] and sorted(result["outcomes"]) == ["added"]
        assert Path(result["path"]) == settings.openrct2.landscape_directory / "Mine.park"
        assert result["park"] == "landscape/Mine.park"
        assert (settings.openrct2.landscape_directory / "Mine.park").is_file()
        assert client.post("/api/selections/1/export", json=body | {"dry_run": True}).json()["exists"]
        assert client.post("/api/selections/1/export", json=body).status_code == 409
        assert client.post("/api/selections/1/export", json=body | {"name": "../x"}).status_code == 422
        assert client.post("/api/selections/1/export", json=body | {"park": "landscape/Nope.park"}).status_code == 404

    def test_export_into_a_saved_game_stays_among_the_saves(self, client: TestClient, settings: Settings) -> None:
        saves = settings.openrct2.save_directory
        saves.mkdir(parents=True, exist_ok=True)
        (saves / "Game.park").write_bytes((settings.openrct2.landscape_directory / "Empty.park").read_bytes())
        client.put(f"/api/selections/1/themes/{path_key(THEME)}/decision", json={"decision": "keep"})
        body = EXPORT | {"name": "Game with trees", "park": "save/Game.park"}
        result = client.post("/api/selections/1/export", json=body).json()
        assert Path(result["path"]) == saves / "Game with trees.park"
        assert (saves / "Game with trees.park").is_file()
        assert (saves / "Game.park").read_bytes() == (settings.openrct2.landscape_directory / "Empty.park").read_bytes()

    def test_exported_park_imports_back(self, client: TestClient) -> None:
        client.put(f"/api/selections/1/themes/{path_key(THEME)}/decision", json={"decision": "keep"})
        client.put(
            f"/api/selections/1/objects/{path_key(FENCE)}/decision", json={"decision": "reject", "all_colors": False}
        )
        assert client.post("/api/selections/1/export", json=EXPORT | {"name": "Mine"}).status_code == 200
        parks = client.get("/api/parks").json()
        assert {"identifier": "landscape/Mine.park", "folder": "landscape", "name": "Mine.park"} in parks
        request = {
            "name": "Imported",
            "park": "landscape/Mine.park",
            "missing_members": "reject",
            "take": "loaded",
            "passive_objects": "undecided",
        }
        imported = client.post("/api/selections/import", json=request)
        assert imported.status_code == 201
        result = imported.json()
        assert result["report"]["kept_themes"] == 1 and result["report"]["missing_members"] == 1
        selection = result["selection"]["identifier"]
        original = client.get(f"/api/selections/1/themes/{path_key(THEME)}").json()["members"]
        copied = client.get(f"/api/selections/{selection}/themes/{path_key(THEME)}").json()["members"]
        assert [member["state"] for member in copied] == [member["state"] for member in original]
        assert client.post("/api/selections/import", json=request).status_code == 409
        unknown = request | {"name": "Other", "park": "landscape/Nope.park"}
        assert client.post("/api/selections/import", json=unknown).status_code == 404

    def test_combine_and_duplicate(self, client: TestClient) -> None:
        client.put(f"/api/selections/1/themes/{path_key(THEME)}/decision", json={"decision": "keep"})
        copy = client.post("/api/selections/1/duplicate", json={"name": "Copy"}).json()
        client.put(
            f"/api/selections/{copy['identifier']}/objects/{path_key(FENCE)}/decision",
            json={"decision": "reject", "all_colors": False},
        )
        body = {
            "first": 1,
            "second": copy["identifier"],
            "operation": "difference",
            "name": "Only fence",
            "dry_run": True,
        }
        preview = client.post("/api/selections/combine", json=body).json()
        assert preview["selection"] is None and preview["themes"] == 0
        assert preview["kept"] == [{"object_type": "scenery_wall", "kept": 1, "limit": 2047}]
        created = client.post("/api/selections/combine", json=body | {"dry_run": False}).json()
        fence = client.get(f"/api/selections/{created['selection']['identifier']}/objects/{path_key(FENCE)}").json()
        assert (fence["state"], fence["origin"]) == ("keep", "own")
        assert client.post("/api/selections/combine", json=body | {"dry_run": False}).status_code == 409
        assert client.post("/api/selections/99/duplicate", json={"name": "Nope"}).status_code == 404

    def test_export_settings_are_kept_per_selection(self, client: TestClient, export_settings: ExportSettings) -> None:
        url = "/api/selections/1/export/settings"
        assert client.get(url).json() is None
        assert client.put(url, json=export_settings.model_dump(mode="json")).status_code == 204
        assert ExportSettings.model_validate(client.get(url).json()) == export_settings
        copy = client.post("/api/selections/1/duplicate", json={"name": "Copy"}).json()
        assert client.get(f"/api/selections/{copy['identifier']}/export/settings").json() == client.get(url).json()
        unknown = export_settings.model_dump(mode="json") | {"new_rides": "sometimes"}
        assert client.put(url, json=unknown).status_code == 422
        assert client.get("/api/selections/99/export/settings").status_code == 404

    def test_custom_objects_leave_the_library(
        self, client: TestClient, settings: Settings, library: LibraryStore
    ) -> None:
        card = client.get("/api/selections/1/objects", params={"listing": "scenery_wall"}).json()["items"][0]
        assert (card["key"], card["removable"]) == (FENCE, True)
        body = {"keys": [FENCE], "scope": "object", "dry_run": True}
        plan = client.post("/api/library/removals", json=body).json()
        assert (plan["objects"], plan["files"], plan["staying"]) == ([{"key": FENCE, "name": "Fence"}], 1, 0)
        assert plan["quarantine"] == str(settings.openrct2.quarantine_directory)
        fence = settings.openrct2.object_directory / "fence.parkobj"
        assert fence.exists()
        assert client.post("/api/library/removals", json=body | {"dry_run": False}).json() == plan
        assert not fence.exists() and (settings.openrct2.quarantine_directory / "fence.parkobj").exists()
        assert [removal.key for removal in library.removals()] == [FENCE]
        assert client.get(f"/api/selections/1/objects/{path_key(FENCE)}").status_code == 404
        members = client.get(f"/api/selections/1/themes/{path_key(THEME)}").json()["members"]
        assert [member["key"] for member in members] == [TREE]
        assert client.post("/api/library/removals", json=body).status_code == 404

    def test_a_built_in_theme_gives_up_only_its_custom_objects(self, client: TestClient, settings: Settings) -> None:
        theme = client.get("/api/selections/1/themes").json()["items"][0]
        assert (theme["removable"], theme["custom_members"]) == (False, 2)
        alone = {"keys": [THEME], "scope": "object", "dry_run": False}
        assert client.post("/api/library/removals", json=alone).status_code == 422
        with_objects = alone | {"scope": "theme_and_objects"}
        removed = client.post("/api/library/removals", json=with_objects).json()
        assert sorted(item["key"] for item in removed["objects"]) == sorted([TREE, FENCE])
        assert removed["staying"] == 1
        left = client.get(f"/api/selections/1/themes/{path_key(THEME)}").json()
        assert (left["theme"]["members"], left["members"]) == (0, [])
        assert sorted(path.name for path in settings.openrct2.quarantine_directory.iterdir()) == [
            "TREE1.DAT",
            "fence.parkobj",
        ]

    def test_several_cards_leave_the_library_together(self, client: TestClient, library: LibraryStore) -> None:
        body = {"keys": [TREE, FENCE, THEME], "scope": "object", "dry_run": True}
        plan = client.post("/api/library/removals", json=body).json()
        assert ([item["key"] for item in plan["objects"]], plan["staying"]) == ([TREE, FENCE], 1)
        removed = client.post("/api/library/removals", json=body | {"dry_run": False}).json()
        assert removed == plan
        assert sorted(removal.key for removal in library.removals()) == sorted([TREE, FENCE])
        assert client.post("/api/library/removals", json=body | {"keys": []}).status_code == 422

    def test_web_page_is_served(self, client: TestClient) -> None:
        assert "editor" in client.get("/").text


def test_game_font_is_served_from_the_installation(
    client: TestClient, settings: Settings, font_file_bytes: bytes
) -> None:
    assert client.get("/api/interface/fonts/small").status_code == 404
    settings.openrct2.fonts_file.write_bytes(font_file_bytes)
    response = client.get("/api/interface/fonts/medium")
    assert (response.status_code, response.headers["content-type"]) == (200, "font/ttf")
    assert client.get("/api/interface/fonts/huge").status_code == 422


def test_missing_web_build_explains_itself(
    settings: Settings,
    live: LiveHub,
    library: LibraryStore,
    custom_themes: CustomThemeStore,
    custom_palettes: CustomPaletteStore,
    tmp_path: Path,
) -> None:
    catalog = CatalogStore(settings.cache.catalog_file)
    decisions = DecisionStore(settings.data.selections_file)
    app = create_app(
        open_context(
            settings,
            catalog,
            UserData(
                decisions=decisions,
                library=library,
                custom_themes=custom_themes,
                custom_palettes=custom_palettes,
            ),
            live,
        ),
        tmp_path / "none",
    )
    with TestClient(app) as test_client:
        assert "just web" in test_client.get("/").text
    decisions.close()
    catalog.close()


class TestCustomThemeApi:
    """Builds a theme of yours, keeps it in a selection, undoes a change and deletes it."""

    def test_a_theme_of_yours_is_built_and_kept(self, client: TestClient) -> None:
        created = client.post("/api/custom-themes", json={"name": "  Village "})
        assert created.status_code == 201
        theme = created.json()
        assert (theme["name"], theme["members"], theme["icon_url"]) == ("Village", [], None)
        key = path_key(theme["key"])
        added = client.post(f"/api/custom-themes/{key}/members/add", json={"keys": [TREE, FENCE], "all_colors": True})
        assert added.json()["previous"] == {TREE: False, FENCE: False}
        assert sorted(added.json()["theme"]["members"]) == sorted([TREE, FENCE])
        card = client.get(f"/api/selections/1/themes/{key}").json()["theme"]
        assert (card["source"], card["editable"], card["removable"], card["members"]) == ("yours", True, False, 2)
        client.put(f"/api/selections/1/themes/{key}/decision", json={"decision": "keep"})
        tree = client.get(f"/api/selections/1/objects/{path_key(TREE)}").json()
        assert (tree["state"], tree["origin"]) == ("keep", "theme")
        assert {link["source"] for link in tree["themes"]} == {"built_in", "yours"}
        found = client.get("/api/selections/1/themes", params={"source": "yours"}).json()
        assert [item["key"] for item in found["items"]] == [theme["key"]]

    def test_members_change_and_undo(self, client: TestClient) -> None:
        key = path_key(client.post("/api/custom-themes", json={"name": "Village"}).json()["key"])
        added = client.post(f"/api/custom-themes/{key}/members/add", json={"keys": [TREE], "all_colors": False})
        reversals = {member: {"restore": was, "expected": True} for member, was in added.json()["previous"].items()}
        removed = client.post(f"/api/custom-themes/{key}/members/remove", json={"keys": [FENCE], "all_colors": False})
        assert removed.json()["previous"] == {FENCE: False}
        outcome = client.post(f"/api/custom-themes/{key}/members/restore", json={"reversals": reversals}).json()
        assert outcome == {"restored": [TREE], "skipped": []}
        assert client.get("/api/custom-themes").json()[0]["members"] == []

    def test_icon_rename_and_delete(self, client: TestClient) -> None:
        key = path_key(client.post("/api/custom-themes", json={"name": "Village"}).json()["key"])
        client.post(f"/api/custom-themes/{key}/members/add", json={"keys": [FENCE, TREE], "all_colors": False})
        assert client.put(f"/api/custom-themes/{key}/icon", json={"icon": TREE}).json()["icon"] == TREE
        assert client.patch(f"/api/custom-themes/{key}", json={"name": "Hamlet"}).json()["name"] == "Hamlet"
        assert client.delete(f"/api/custom-themes/{key}").status_code == 204
        assert client.get("/api/custom-themes").json() == []
        assert client.delete(f"/api/custom-themes/{key}").status_code == 404

    def test_refusals(self, client: TestClient) -> None:
        key = path_key(client.post("/api/custom-themes", json={"name": "Village"}).json()["key"])
        assert client.post("/api/custom-themes", json={"name": "village"}).status_code == 409
        assert client.post("/api/custom-themes", json={"name": "   "}).status_code == 422
        group = {"keys": [THEME], "all_colors": False}
        assert client.post(f"/api/custom-themes/{key}/members/add", json=group).status_code == 422
        assert client.put(f"/api/custom-themes/{key}/icon", json={"icon": TREE}).status_code == 422
        unknown = path_key("custom:" + "0" * 32)
        assert client.patch(f"/api/custom-themes/{unknown}", json={"name": "Other"}).status_code == 404
        assert client.get(f"/api/selections/1/themes/{unknown}").status_code == 404
        built_in = client.get(f"/api/selections/1/themes/{path_key(THEME)}").json()["theme"]
        assert built_in["editable"] is False

    def test_a_kept_theme_of_yours_becomes_a_game_tab(self, client: TestClient, settings: Settings) -> None:
        theme = client.post("/api/custom-themes", json={"name": "Village"}).json()
        key = path_key(theme["key"])
        client.post(f"/api/custom-themes/{key}/members/add", json={"keys": [TREE, FENCE], "all_colors": False})
        client.put(f"/api/selections/1/themes/{key}/decision", json={"decision": "keep"})
        body = EXPORT | {"name": "Village park"}
        preview = client.post("/api/selections/1/export", json=body | {"dry_run": True}).json()
        assert preview["tabs"] == ["Village"]
        assert "Village" in preview["outcomes"]["added"]
        result = client.post("/api/selections/1/export", json=body).json()
        assert result["tabs"] == ["Village"]
        tab = (
            settings.openrct2.generated_object_directory
            / f"objectselector.scenery_group.{theme['key'][len('custom:'):]}.parkobj"
        )
        assert tab.is_file()
        again = client.post("/api/selections/1/export", json=body | {"name": "Village park 2"}).json()
        assert again["tabs"] == []
        request = {
            "name": "Imported",
            "park": "landscape/Village park.park",
            "missing_members": "reject",
            "take": "loaded",
            "passive_objects": "undecided",
        }
        imported = client.post("/api/selections/import", json=request).json()
        selection = imported["selection"]["identifier"]
        card = client.get(f"/api/selections/{selection}/themes/{key}").json()["theme"]
        assert card["decision"] == "keep"

    def test_an_exported_theme_is_recognized_elsewhere(
        self, client: TestClient, settings: Settings, live: LiveHub, tmp_path: Path
    ) -> None:
        theme = client.post("/api/custom-themes", json={"name": "Village"}).json()
        key = path_key(theme["key"])
        client.post(f"/api/custom-themes/{key}/members/add", json={"keys": [TREE, FENCE], "all_colors": False})
        client.put(f"/api/selections/1/themes/{key}/decision", json={"decision": "keep"})
        client.post("/api/selections/1/export", json=EXPORT | {"name": "Shared park"})
        catalog = CatalogStore(settings.cache.catalog_file)
        run_index(settings, catalog, workers=1)
        similarity = SimilarityStore(catalog.connection)
        run_grouping(catalog, similarity)
        run_theme_analysis(catalog, similarity, ThemeStore(catalog.connection))
        elsewhere = tmp_path / "elsewhere"
        data = UserData(
            decisions=DecisionStore(elsewhere / "selections.sqlite"),
            library=LibraryStore(elsewhere / "library.sqlite"),
            custom_themes=CustomThemeStore(elsewhere / "custom_themes.sqlite"),
            custom_palettes=CustomPaletteStore(elsewhere / "custom_palettes.sqlite"),
        )
        app = create_app(open_context(settings, catalog, data, live), tmp_path / "none")
        with TestClient(app, headers={CLIENT_HEADER: "elsewhere"}) as other:
            found = other.get("/api/selections/1/themes", params={"text": "village"}).json()["items"]
            assert [(card["adoptable"], card["editable"], card["members"]) for card in found] == [(True, False, 2)]
            adopted = other.post("/api/custom-themes/adopt", json={"key": found[0]["key"]})
            assert adopted.status_code == 201
            assert adopted.json()["key"] == theme["key"]
            assert sorted(adopted.json()["members"]) == sorted([TREE, FENCE])
            assert (
                other.get("/api/selections/1/themes", params={"source": "custom", "text": "village"}).json()["total"]
                == 0
            )
        data.close()
        catalog.close()


CYAN = "json:rct2.water.wtrcyan"
SHARED_PALETTE_TOKEN = "abcdef0123456789abcdef0123456789"
SHARED_PALETTE = f"json:objectselector.water.{SHARED_PALETTE_TOKEN}"
SAMPLE = "json:rct2.scenery_small.tcf"
WARM_RECIPE = {
    "whole": {"hue": 0, "saturation": 0, "lightness": 0, "contrast": 0, "warmth": 40},
    "ramps": {
        "5": {
            "adjustment": {"hue": -60, "saturation": 20, "lightness": 0, "contrast": 0, "warmth": 0},
            "pins": {"11": [255, 220, 120]},
        }
    },
    "other": {},
    "waves": {"adjustment": {"hue": 0, "saturation": 0, "lightness": 0, "contrast": 0, "warmth": 0}, "pins": {}},
    "sparkles": {"adjustment": {"hue": 0, "saturation": 0, "lightness": 0, "contrast": 0, "warmth": 0}, "pins": {}},
    "automatic_weather": True,
    "allow_ducks": False,
}


def water_manifest(identifier: str, name: str, *, ducks: bool) -> dict[str, object]:
    palettes: dict[str, object] = {"general": {"index": 10, "colours": ["#204060"] * 236}}
    for level in range(3):
        palettes[f"waves-{level}"] = {"index": 16 * (level + 1), "colours": ["#3080A0"] * 15}
        palettes[f"sparkles-{level}"] = {"index": 80 + 16 * level, "colours": ["#C0F0F0"] * 15}
    return {
        "id": identifier,
        "objectType": "water",
        "authors": ["Chris Sawyer"],
        "strings": {"name": {"en-GB": name}},
        "properties": {"allowDucks": ducks, "palettes": palettes},
    }


@pytest.fixture
def waters(settings: Settings) -> None:
    """Natural Water among the built-in objects, "Shared lake" exported by the selector elsewhere, and a sample
    object for palette previews."""
    built_in = settings.openrct2.vanilla_object_directory / "rct2"
    (built_in / "wtrcyan.json").write_text(
        json.dumps(water_manifest("rct2.water.wtrcyan", "Natural Water", ducks=True)), encoding="utf-8"
    )
    shared = water_manifest(f"objectselector.water.{SHARED_PALETTE_TOKEN}", "Shared lake", ducks=False)
    with zipfile.ZipFile(settings.openrct2.object_directory / "shared.parkobj", "w") as archive:
        archive.writestr("object.json", json.dumps(shared))
    sample = {
        "id": "rct2.scenery_small.tcf",
        "objectType": "scenery_wall",
        "strings": {"name": {"en-GB": "Fir tree"}},
        "properties": {"height": 8},
        "images": ["$G1[0]", "$G1[0]"],
    }
    (built_in / "tcf.json").write_text(json.dumps(sample), encoding="utf-8")


@pytest.fixture
def palette_client(waters: None, client: TestClient) -> TestClient:
    """The editor over the test installation with ``waters`` added before indexing."""
    return client


class TestPaletteApi:
    """Lists palettes, makes one of yours, edits, keeps, switches and deletes it."""

    def test_palettes_are_listed_with_their_colors(self, palette_client: TestClient) -> None:
        cards = palette_client.get("/api/selections/1/palettes").json()
        by_key = {card["key"]: card for card in cards}
        assert (by_key[CYAN]["source"], by_key[CYAN]["adoptable"]) == ("built_in", False)
        assert (by_key[SHARED_PALETTE]["source"], by_key[SHARED_PALETTE]["adoptable"]) == ("custom", True)
        assert len(by_key[CYAN]["palettes"]["general"]) == 236
        assert by_key[CYAN]["palettes"]["allow_ducks"]
        assert by_key[CYAN]["yours"] is None

    def test_a_palette_of_yours_is_made_edited_and_deleted(self, palette_client: TestClient) -> None:
        created = palette_client.post("/api/palettes", json={"start": CYAN})
        assert created.status_code == 201
        item = created.json()
        key = path_key(item["key"])
        assert (item["name"], item["yours"]["start_name"]) == ("New palette", "Natural Water")
        preview = palette_client.post(f"/api/palettes/{key}/preview", json={"recipe": WARM_RECIPE}).json()
        assert preview["general"] != item["palettes"]["general"]
        assert preview["general"][5 * 12 + 11] == [255, 220, 120]
        saved = palette_client.put(f"/api/palettes/{key}/recipe", json=WARM_RECIPE).json()
        assert saved["palettes"] == preview
        assert palette_client.patch(f"/api/palettes/{key}", json={"name": " Autumn "}).json()["name"] == "Autumn"
        first = palette_client.get("/api/selections/1/palettes").json()[0]
        assert (first["key"], first["source"], first["yours"]["recipe"]["allow_ducks"]) == (item["key"], "yours", False)
        assert palette_client.delete(f"/api/palettes/{key}").status_code == 204
        assert item["key"] not in {card["key"] for card in palette_client.get("/api/selections/1/palettes").json()}

    def test_base_color_gives_slider_values(self, palette_client: TestClient) -> None:
        key = path_key(palette_client.post("/api/palettes", json={"start": CYAN}).json()["key"])
        body = {"recipe": WARM_RECIPE, "target": "waves", "color": [200, 60, 60]}
        adjustment = palette_client.post(f"/api/palettes/{key}/base-color", json=body).json()
        assert adjustment["warmth"] == 0
        assert adjustment["hue"] != 0
        assert palette_client.post(f"/api/palettes/{key}/base-color", json=body | {"target": 18}).status_code == 422

    def test_keeping_a_palette_switches_the_park(self, palette_client: TestClient) -> None:
        palette_client.put(
            f"/api/selections/1/objects/{path_key(CYAN)}/decision", json={"decision": "keep", "all_colors": False}
        )
        mine = palette_client.post("/api/palettes/copy", json={"key": CYAN}).json()
        assert mine["name"] == "Copy of Natural Water"
        result = palette_client.put(
            f"/api/selections/1/objects/{path_key(mine['key'])}/decision",
            json={"decision": "keep", "all_colors": False},
        ).json()
        assert result["previous"] == {mine["key"]: None, CYAN: "keep"}
        states = {card["key"]: card["state"] for card in palette_client.get("/api/selections/1/palettes").json()}
        assert (states[mine["key"]], states[CYAN]) == ("keep", "undecided")

    def test_shared_palettes_can_be_adopted(self, palette_client: TestClient) -> None:
        adopted = palette_client.post("/api/palettes/adopt", json={"key": SHARED_PALETTE})
        assert adopted.status_code == 201
        assert adopted.json()["key"] == SHARED_PALETTE
        assert palette_client.post("/api/palettes/adopt", json={"key": CYAN}).status_code == 422

    def test_mistakes_are_explained(self, palette_client: TestClient) -> None:
        assert palette_client.post("/api/palettes", json={"start": TREE}).status_code == 422
        first = palette_client.post("/api/palettes", json={"start": CYAN}).json()
        second = palette_client.post("/api/palettes", json={"start": CYAN}).json()
        renamed = palette_client.patch(f"/api/palettes/{path_key(second['key'])}", json={"name": first["name"]})
        assert renamed.status_code == 409
        missing = path_key(f"json:objectselector.water.{'0' * 32}")
        assert palette_client.put(f"/api/palettes/{missing}/recipe", json=WARM_RECIPE).status_code == 404

    def test_samples_are_served_as_palette_indices(self, palette_client: TestClient) -> None:
        samples = palette_client.get("/api/palettes/samples").json()
        assert [(sample["key"], sample["group"]) for sample in samples] == [(SAMPLE, "scenery")]
        tried = palette_client.get(f"/api/palettes/samples/{path_key(TREE)}").json()
        assert base64.b64decode(tried["pixels"]) == bytes([20, 58])
        assert (tried["width"], tried["height"]) == (2, 1)
        mine = path_key(palette_client.post("/api/palettes", json={"start": CYAN}).json()["key"])
        assert palette_client.get(f"/api/palettes/samples/{mine}").status_code == 404


def test_ride_colors_come_from_the_palette_file(settings: Settings, waters: None, client: TestClient) -> None:
    settings.openrct2.palettes_file.write_bytes(color_map_archive(84))
    table = client.get("/api/palettes/ride-colors").json()
    assert [len(table["left"]), len(table["original"]), len(table["right"])] == [20, 32, 20]
    assert table["original"][0]["identifier"] == "black"
    assert table["original"][0]["shades"][:3] == [253, 255, 255]


def test_ride_colors_need_a_palette_file(client: TestClient) -> None:
    assert client.get("/api/palettes/ride-colors").status_code == 404


def test_the_standard_palette_has_every_game_color(client: TestClient) -> None:
    colors = client.get("/api/palettes/standard").json()
    assert len(colors) == 256
    assert colors[255] == [255, 255, 255]


class TestRevealScenario:
    """Shows an exported park in the file manager, only for the computer running the editor."""

    def test_a_local_page_opens_the_folder(self, client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
        shown: list[Path] = []
        monkeypatch.setattr("objectselector.server.app.reveal", shown.append)
        local = TestClient(client.app, headers={CLIENT_HEADER: "local"}, client=("127.0.0.1", 50000))
        assert local.post("/api/parks/reveal", json={"park": "landscape/Empty.park"}).status_code == 204
        assert [path.name for path in shown] == ["Empty.park"]
        assert local.post("/api/parks/reveal", json={"park": "landscape/Nope.park"}).status_code == 404

    def test_another_device_is_refused(self, client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
        shown: list[Path] = []
        monkeypatch.setattr("objectselector.server.app.reveal", shown.append)
        assert client.post("/api/parks/reveal", json={"park": "landscape/Empty.park"}).status_code == 403
        assert not shown


def test_malformed_requests_are_logged(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        assert client.post("/api/parks/reveal", json={}).status_code == 422
    assert "Refused POST /api/parks/reveal" in caplog.text
