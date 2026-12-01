from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Final

from fastapi import APIRouter, FastAPI, Header, Query, Request, Response, WebSocket
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from objectselector import messages
from objectselector.browse.importing import ImportOptions
from objectselector.browse.queries import ObjectQuery, RideFilter, ThemeQuery, find_objects, find_themes
from objectselector.browse.selection import kept_counts
from objectselector.browse.service import EditorService
from objectselector.browse.view import CatalogView
from objectselector.decisions.model import RestoreOutcome, Reversal
from objectselector.errors import (
    CustomThemeExistsError,
    DestinationExistsError,
    IconNotMemberError,
    InvalidParkNameError,
    InvalidThemeDecisionError,
    NotAdoptableError,
    NotRemovableError,
    NotThemeableError,
    ObjectLimitError,
    OutsideObjectFolderError,
    ParkFormatError,
    SelectionExistsError,
    SelectorError,
    UnknownCustomThemeError,
    UnknownObjectError,
    UnknownParkError,
    UnknownSelectionError,
)
from objectselector.export.injection import InjectionOptions
from objectselector.export.limits import OBJECT_LIMITS
from objectselector.export.settings import ExportSettings
from objectselector.interface.glyphs import FontStyle
from objectselector.server import presenters
from objectselector.server.fonts import FontProvider
from objectselector.server.images import ImageProvider
from objectselector.server.live import LiveHub
from objectselector.server.schemas import (
    AdoptBody,
    CombineBody,
    CombineResult,
    CustomThemeItem,
    CustomThemeName,
    DecisionBody,
    ErrorBody,
    ExportBody,
    ExportResult,
    IconBody,
    ImportBody,
    ImportResult,
    KeptCount,
    MemberKeys,
    MembershipResult,
    MembershipReversalsBody,
    ObjectCard,
    ObjectDecisionBody,
    ObjectDecisionResult,
    ObjectDetail,
    ObjectListParameters,
    Page,
    ParkItem,
    RemovalBody,
    RemovalResult,
    RemovedObject,
    ReversalsBody,
    RideFacets,
    SelectionItem,
    SelectionName,
    Summary,
    ThemeCard,
    ThemeDecisionResult,
    ThemeDetail,
    ThemeListParameters,
)

PNG_TYPE: Final = "image/png"
FONT_TYPE: Final = "font/ttf"
IMAGE_CACHE_HEADER: Final = {"Cache-Control": "max-age=86400"}
ERROR_STATUS: Final[dict[type[SelectorError], int]] = {
    UnknownSelectionError: 404,
    UnknownObjectError: 404,
    UnknownParkError: 404,
    UnknownCustomThemeError: 404,
    SelectionExistsError: 409,
    CustomThemeExistsError: 409,
    DestinationExistsError: 409,
    ObjectLimitError: 422,
    InvalidParkNameError: 422,
    ParkFormatError: 422,
    InvalidThemeDecisionError: 422,
    NotRemovableError: 422,
    OutsideObjectFolderError: 422,
    NotThemeableError: 422,
    IconNotMemberError: 422,
    NotAdoptableError: 422,
}
BAD_REQUEST: Final = 400
NOT_FOUND: Final = 404
CLIENT_HEADER: Final = "X-Editor-Client"

EditorClient = Annotated[str, Header(alias=CLIENT_HEADER, min_length=1)]


@dataclass(frozen=True)
class AppContext:
    service: EditorService
    images: ImageProvider
    fonts: FontProvider
    live: LiveHub


def selections_router(service: EditorService) -> APIRouter:
    router = APIRouter(prefix="/api/selections")

    @router.get("")
    def list_selections() -> list[SelectionItem]:
        return [SelectionItem(identifier=item.identifier, name=item.name) for item in service.selections()]

    @router.post("", status_code=201)
    def create_selection(body: SelectionName, client: EditorClient) -> SelectionItem:
        created = service.create(body.name.strip(), origin=client)
        return SelectionItem(identifier=created.identifier, name=created.name)

    @router.post("/import", status_code=201)
    def import_selection(body: ImportBody, client: EditorClient) -> ImportResult:
        options = ImportOptions(take=body.take, passive=body.passive_objects, missing=body.missing_members)
        created, report = service.import_selection(
            name=body.name.strip(), park=body.park, options=options, origin=client
        )
        return ImportResult(selection=SelectionItem(identifier=created.identifier, name=created.name), report=report)

    @router.post("/combine")
    def combine_selections(body: CombineBody, client: EditorClient) -> CombineResult:
        combination = service.combination(body.first, body.second, body.operation)
        preview = service.combination_snapshot(combination)
        kept = kept_counts(preview.view, preview.state)
        created = (
            None
            if body.dry_run
            else service.create_combined(name=body.name.strip(), combination=combination, origin=client)
        )
        return CombineResult(
            selection=None if created is None else SelectionItem(identifier=created.identifier, name=created.name),
            kept=[
                KeptCount(object_type=object_type, kept=count, limit=OBJECT_LIMITS[object_type])
                for object_type, count in sorted(kept.items())
            ],
            themes=len(combination.themes),
        )

    @router.post("/{selection}/duplicate", status_code=201)
    def duplicate_selection(selection: int, body: SelectionName, client: EditorClient) -> SelectionItem:
        created = service.duplicate(selection, body.name.strip(), origin=client)
        return SelectionItem(identifier=created.identifier, name=created.name)

    @router.patch("/{selection}")
    def rename_selection(selection: int, body: SelectionName, client: EditorClient) -> SelectionItem:
        renamed = service.rename(selection, body.name.strip(), origin=client)
        return SelectionItem(identifier=renamed.identifier, name=renamed.name)

    @router.delete("/{selection}", status_code=204)
    def delete_selection(selection: int, client: EditorClient) -> None:
        service.delete(selection, origin=client)

    @router.get("/{selection}/summary")
    def get_summary(selection: int) -> Summary:
        snapshot = service.snapshot(selection)
        return presenters.selection_summary(snapshot.view, snapshot.state)

    return router


def exports_router(service: EditorService) -> APIRouter:
    router = APIRouter(prefix="/api/selections/{selection}/export")
    exports = service.exports

    @router.get("/settings")
    def get_export_settings(selection: int) -> ExportSettings | None:
        return exports.settings(selection)

    @router.put("/settings", status_code=204)
    def save_export_settings(selection: int, body: ExportSettings, client: EditorClient) -> None:
        exports.save_settings(selection, body, origin=client)

    @router.post("")
    def export(selection: int, body: ExportBody) -> ExportResult:
        options = InjectionOptions(
            new_rides=body.new_rides,
            unused_undecided=body.unused_undecided,
            used_undecided=body.used_undecided,
            kept_passive=body.kept_passive,
        )
        if body.dry_run:
            parks = service.exports.parks
            exists = parks.destination(parks.find(body.park), body.name).exists()
            outcome = exports.preview(selection, park=body.park, name=body.name, options=options)
        else:
            exists = True
            outcome = exports.export(
                selection, park=body.park, name=body.name, options=options, overwrite=body.overwrite
            )
        report = outcome.injection.report
        return ExportResult(
            path=str(outcome.destination),
            written=not body.dry_run,
            exists=exists,
            outcomes=report.names,
            already_present=report.already_present,
            skipped=report.skipped,
            rides_exact=outcome.injection.rides_exact,
            tabs=outcome.tabs,
        )

    return router


def objects_router(service: EditorService) -> APIRouter:
    router = APIRouter(prefix="/api/selections/{selection}/objects")

    @router.get("")
    def list_objects(selection: int, parameters: Annotated[ObjectListParameters, Query()]) -> Page[ObjectCard]:
        snapshot = service.snapshot(selection)
        query = ObjectQuery(
            listing=parameters.listing,
            text=parameters.text,
            by_set=parameters.by_set,
            status=parameters.status,
            theme=parameters.theme,
            problem=parameters.problem,
            sort=parameters.sort,
            rides=RideFilter(
                category=parameters.category,
                ride_type=parameters.ride_type,
                sells=parameters.sells,
                group_by_ride_type=parameters.group_by_ride_type,
            ),
        )
        keys = find_objects(snapshot.view, snapshot.state, query)
        window = keys[parameters.offset : parameters.offset + parameters.limit]
        items = [presenters.object_card(snapshot.view, snapshot.state, key, by_set=parameters.by_set) for key in window]
        return Page[ObjectCard](total=len(keys), offset=parameters.offset, items=items)

    @router.post("/restore")
    def restore_objects(selection: int, body: ReversalsBody, client: EditorClient) -> RestoreOutcome:
        return service.restore_objects(selection, body.reversals, origin=client)

    @router.put("/{key:path}/decision")
    def decide_object(selection: int, key: str, body: ObjectDecisionBody, client: EditorClient) -> ObjectDecisionResult:
        view = service.view
        entry = service.object(key)
        keys = view.sets[entry.set_key] if body.all_colors else [key]
        previous = service.decide_objects(selection, dict.fromkeys(keys, body.decision), origin=client)
        snapshot = service.snapshot(selection)
        snapshot.view.object(key)
        detail = presenters.object_detail(snapshot.view, snapshot.state, key)
        return ObjectDecisionResult(detail=detail, previous=previous)

    @router.get("/{key:path}")
    def get_object(selection: int, key: str) -> ObjectDetail:
        snapshot = service.snapshot(selection)
        snapshot.view.object(key)
        return presenters.object_detail(snapshot.view, snapshot.state, key)

    return router


def themes_router(service: EditorService) -> APIRouter:
    router = APIRouter(prefix="/api/selections/{selection}/themes")

    @router.get("")
    def list_themes(selection: int, parameters: Annotated[ThemeListParameters, Query()]) -> Page[ThemeCard]:
        snapshot = service.snapshot(selection)
        query = ThemeQuery(
            text=parameters.text,
            source=parameters.source,
            status=parameters.status,
            contains=parameters.contains,
            sort=parameters.sort,
        )
        keys = find_themes(snapshot.view, snapshot.state, query)
        window = keys[parameters.offset : parameters.offset + parameters.limit]
        items = [presenters.theme_card(snapshot.view, snapshot.state, key) for key in window]
        return Page[ThemeCard](total=len(keys), offset=parameters.offset, items=items)

    @router.put("/{key:path}/decision")
    def decide_theme(selection: int, key: str, body: DecisionBody, client: EditorClient) -> ThemeDecisionResult:
        previous = service.decide_theme(selection, key, body.decision, origin=client)
        snapshot = service.snapshot(selection)
        snapshot.view.theme(key)
        return ThemeDecisionResult(theme=presenters.theme_card(snapshot.view, snapshot.state, key), previous=previous)

    @router.post("/{key:path}/restore")
    def restore_theme(selection: int, key: str, body: Reversal, client: EditorClient) -> RestoreOutcome:
        return service.restore_theme(selection, key, body, origin=client)

    @router.get("/{key:path}")
    def get_theme(selection: int, key: str) -> ThemeDetail:
        snapshot = service.snapshot(selection)
        snapshot.view.theme(key)
        return presenters.theme_detail(snapshot.view, snapshot.state, key)

    return router


def member_keys(view: CatalogView, body: MemberKeys) -> list[str]:
    """The objects a request names, each widened to its whole color set when ``all_colors`` is set."""
    if not body.all_colors:
        return body.keys
    return list(dict.fromkeys(member for key in body.keys for member in view.sets[view.object(key).set_key]))


def custom_themes_router(service: EditorService) -> APIRouter:
    """Themes of yours, shared by every selection; each selection keeps or rejects them through ``themes_router``."""
    router = APIRouter(prefix="/api/custom-themes")
    builder = service.themes

    def item(key: str) -> CustomThemeItem:
        return presenters.custom_theme_item(service.view, key)

    @router.get("")
    def list_custom_themes() -> list[CustomThemeItem]:
        return [item(theme.key) for theme in builder.themes()]

    @router.post("", status_code=201)
    def create_custom_theme(body: CustomThemeName, client: EditorClient) -> CustomThemeItem:
        return item(builder.create(body.name, origin=client).key)

    @router.post("/adopt", status_code=201)
    def adopt_custom_theme(body: AdoptBody, client: EditorClient) -> CustomThemeItem:
        return item(builder.adopt(body.key, origin=client).key)

    @router.patch("/{key}")
    def rename_custom_theme(key: str, body: CustomThemeName, client: EditorClient) -> CustomThemeItem:
        return item(builder.rename(key, body.name, origin=client).key)

    @router.delete("/{key}", status_code=204)
    def delete_custom_theme(key: str, client: EditorClient) -> None:
        builder.delete(key, origin=client)

    @router.post("/{key}/members/add")
    def add_members(key: str, body: MemberKeys, client: EditorClient) -> MembershipResult:
        changes = dict.fromkeys(member_keys(service.view, body), True)
        previous = builder.change(key, changes, origin=client)
        return MembershipResult(theme=item(key), previous=previous)

    @router.post("/{key}/members/remove")
    def remove_members(key: str, body: MemberKeys, client: EditorClient) -> MembershipResult:
        changes = dict.fromkeys(member_keys(service.view, body), False)
        previous = builder.change(key, changes, origin=client)
        return MembershipResult(theme=item(key), previous=previous)

    @router.post("/{key}/members/restore")
    def restore_members(key: str, body: MembershipReversalsBody, client: EditorClient) -> RestoreOutcome:
        return builder.restore(key, body.reversals, origin=client)

    @router.put("/{key}/icon")
    def set_icon(key: str, body: IconBody, client: EditorClient) -> CustomThemeItem:
        return item(builder.set_icon(key, body.icon, origin=client).key)

    return router


def library_router(service: EditorService) -> APIRouter:
    router = APIRouter(prefix="/api/library")

    @router.post("/removals")
    def remove_from_library(body: RemovalBody, client: EditorClient) -> RemovalResult:
        if body.dry_run:
            entries = service.removal_plan(body.key, body.scope)
            objects = [RemovedObject(key=entry.key, name=entry.name) for entry in entries]
            files = sum(len(entry.files) for entry in entries)
        else:
            removals = service.remove_from_library(body.key, body.scope, origin=client)
            objects = [RemovedObject(key=removal.key, name=removal.name) for removal in removals]
            files = sum(len(removal.files) for removal in removals)
        return RemovalResult(objects=objects, files=files, quarantine=str(service.removals.quarantine_directory))

    return router


def files_router(service: EditorService, images: ImageProvider) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/parks")
    def list_parks() -> list[ParkItem]:
        return [
            ParkItem(identifier=park.identifier, folder=park.folder, name=park.path.name)
            for park in service.exports.parks.listing()
        ]

    @router.get("/rides")
    def ride_facets() -> RideFacets:
        return presenters.ride_facets(service.view)

    @router.get("/files/{identifier}/thumbnail")
    def thumbnail(identifier: str) -> Response:
        return png_response(images.thumbnail(identifier))

    @router.get("/files/{identifier}/views/{index}")
    def view(identifier: str, index: int) -> Response:
        return png_response(images.view_png(identifier, index))

    return router


def interface_router(fonts: FontProvider) -> APIRouter:
    router = APIRouter(prefix="/api/interface")

    @router.get("/fonts/{style}")
    def font(style: FontStyle) -> Response:
        return cached_response(fonts.font(style), FONT_TYPE)

    return router


def cached_response(data: bytes | None, media_type: str) -> Response:
    if data is None:
        return Response(status_code=NOT_FOUND)
    return Response(content=data, media_type=media_type, headers=IMAGE_CACHE_HEADER)


def png_response(data: bytes | None) -> Response:
    return cached_response(data, PNG_TYPE)


def error_status(error: SelectorError) -> int:
    return next((status for kind, status in ERROR_STATUS.items() if isinstance(error, kind)), BAD_REQUEST)


def mount_web(app: FastAPI, web_directory: Path) -> None:
    """Serves the built editor page; before the first build, the root explains how to build it."""
    if (web_directory / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web_directory, html=True), name="web")
        return

    @app.get("/", response_class=HTMLResponse)
    def missing_web() -> str:
        return f"<p>{messages.WEB_BUILD_MISSING}</p>"


def create_app(context: AppContext, web_directory: Path) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        async with context.live.running():
            yield

    app = FastAPI(title="Object Selector", lifespan=lifespan)

    @app.exception_handler(SelectorError)
    def handle_selector_error(_: Request, error: SelectorError) -> JSONResponse:
        return JSONResponse(status_code=error_status(error), content=ErrorBody(message=str(error)).model_dump())

    @app.websocket("/api/live")
    async def live(socket: WebSocket) -> None:
        await context.live.serve(socket)

    app.include_router(selections_router(context.service))
    app.include_router(exports_router(context.service))
    app.include_router(objects_router(context.service))
    app.include_router(themes_router(context.service))
    app.include_router(custom_themes_router(context.service))
    app.include_router(library_router(context.service))
    app.include_router(files_router(context.service, context.images))
    app.include_router(interface_router(context.fonts))
    mount_web(app, web_directory)
    return app
