from urllib.parse import quote

from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession

from objectselector.server.app import CLIENT_HEADER
from objectselector.server.live import LiveHub
from tests.server.conftest import EDITOR

TREE = "dat:00000001|TREE1   |00000005"
FENCE = "json:a.scenery_wall.fence"
OTHER_EDITOR = "editor-two"
LIVE = "/api/live"


def next_change(socket: WebSocketTestSession) -> dict[str, object]:
    while (message := socket.receive_json())["type"] != "change":
        pass
    return dict(message)


def next_heartbeat(socket: WebSocketTestSession) -> dict[str, object]:
    while (message := socket.receive_json())["type"] != "heartbeat":
        pass
    return dict(message)


class TestLiveScenario:
    """One page listens while two pages make changes."""

    def test_a_page_hears_every_change_in_order(self, client: TestClient, live: LiveHub) -> None:
        with client.websocket_connect(LIVE) as socket:
            hello = socket.receive_json()
            assert hello == {"type": "heartbeat", "revision": 0, "instance": live.instance}
            client.put(
                f"/api/selections/1/objects/{quote(TREE, safe='')}/decision",
                json={"decision": "keep", "all_colors": False},
                headers={CLIENT_HEADER: OTHER_EDITOR},
            )
            assert next_change(socket) == {
                "type": "change",
                "revision": 1,
                "kind": "objects",
                "selection": 1,
                "keys": [TREE],
                "origin": OTHER_EDITOR,
            }
            created = client.post("/api/selections", json={"name": "City"}).json()
            change = next_change(socket)
            assert (change["revision"], change["kind"], change["selection"]) == (2, "selections", created["identifier"])
            assert (change["keys"], change["origin"]) == ([], EDITOR)

    def test_heartbeats_repeat_the_latest_revision(self, client: TestClient, live: LiveHub) -> None:
        with client.websocket_connect(LIVE) as socket:
            assert next_heartbeat(socket)["revision"] == 0
            client.post("/api/selections", json={"name": "City"})
            assert next_change(socket)["revision"] == 1
            assert next_heartbeat(socket) == {"type": "heartbeat", "revision": 1, "instance": live.instance}

    def test_every_open_page_hears_a_change(self, client: TestClient) -> None:
        with client.websocket_connect(LIVE) as first, client.websocket_connect(LIVE) as second:
            client.patch("/api/selections/1", json={"name": "Renamed"})
            assert next_change(first) == next_change(second)

    def test_a_closed_page_stops_listening(self, client: TestClient, live: LiveHub) -> None:
        with client.websocket_connect(LIVE) as socket:
            socket.receive_json()
            assert len(live.subscribers) == 1
        client.post("/api/selections", json={"name": "City"})
        assert not live.subscribers

    def test_a_library_removal_reaches_every_page(self, client: TestClient) -> None:
        with client.websocket_connect(LIVE) as socket:
            body = {"keys": [FENCE], "scope": "object", "dry_run": False}
            client.post("/api/library/removals", json=body, headers={CLIENT_HEADER: OTHER_EDITOR})
            change = next_change(socket)
            assert (change["kind"], change["selection"], change["keys"]) == ("library", 0, [FENCE])
