import asyncio
import threading
import uuid
from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager, contextmanager, suppress

from fastapi import WebSocket, WebSocketDisconnect

from objectselector.browse.changes import Change
from objectselector.server.schemas import ChangeMessage, HeartbeatMessage

type LiveMessage = ChangeMessage | HeartbeatMessage


class LiveHub:
    """Passes every saved change to each open editor page and keeps those pages informed with heartbeats.

    Changes arrive from the web server's worker threads and are handed over to the event loop serving the pages,
    in the order of their revision numbers. A heartbeat repeats the latest revision, so a page that missed a change
    notices it, and names this run of the server, so a page notices a restart.
    """

    def __init__(self, *, heartbeat_seconds: float) -> None:
        self.heartbeat_seconds = heartbeat_seconds
        self.instance = uuid.uuid4().hex
        self.revision = 0
        self.counter = threading.Lock()
        self.subscribers: set[asyncio.Queue[LiveMessage]] = set()
        self.loop: asyncio.AbstractEventLoop | None = None

    def heartbeat(self) -> HeartbeatMessage:
        with self.counter:
            return HeartbeatMessage(revision=self.revision, instance=self.instance)

    def changed(self, change: Change) -> None:
        with self.counter:
            self.revision += 1
            message = ChangeMessage(
                revision=self.revision,
                kind=change.kind,
                selection=change.selection,
                keys=list(change.keys),
                origin=change.origin,
            )
            if self.loop is not None:
                self.loop.call_soon_threadsafe(self.broadcast, message)

    def broadcast(self, message: LiveMessage) -> None:
        for queue in self.subscribers:
            queue.put_nowait(message)

    @asynccontextmanager
    async def running(self) -> AsyncGenerator[None]:
        """Serves pages while the web server runs, sending a heartbeat every few seconds."""
        self.loop = asyncio.get_running_loop()
        beating = asyncio.create_task(self.beat())
        try:
            yield
        finally:
            beating.cancel()
            with suppress(asyncio.CancelledError):
                await beating
            self.loop = None

    async def beat(self) -> None:
        while True:
            await asyncio.sleep(self.heartbeat_seconds)
            self.broadcast(self.heartbeat())

    @contextmanager
    def subscription(self) -> Generator[asyncio.Queue[LiveMessage]]:
        queue: asyncio.Queue[LiveMessage] = asyncio.Queue()
        self.subscribers.add(queue)
        try:
            yield queue
        finally:
            self.subscribers.discard(queue)

    async def serve(self, socket: WebSocket) -> None:
        """Keeps one page up to date until it goes away; pages only listen, so anything they send is ignored."""
        await socket.accept()
        with self.subscription() as queue:
            forwarding = asyncio.create_task(self.forward(socket, queue))
            try:
                with suppress(WebSocketDisconnect):
                    while True:
                        await socket.receive_text()
            finally:
                forwarding.cancel()
                with suppress(asyncio.CancelledError):
                    await forwarding

    async def forward(self, socket: WebSocket, queue: asyncio.Queue[LiveMessage]) -> None:
        with suppress(WebSocketDisconnect):
            await socket.send_text(self.heartbeat().model_dump_json())
            while True:
                message = await queue.get()
                await socket.send_text(message.model_dump_json())
