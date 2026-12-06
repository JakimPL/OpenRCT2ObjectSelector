import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Final

from fastapi import APIRouter, FastAPI, Header, Query, Request, Response, WebSocket
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from objectselector import messages
from objectselector.browse.importing import ImportOptions
from objectselector.browse.palettes import palette_keys
from objectselector.browse.parks import ParkFile
from objectselector.browse.queries import ObjectQuery, RideFilter, ThemeQuery, find_objects, find_themes
from objectselector.browse.selection import kept_counts
from objectselector.browse.service import EditorService
from objectselector.browse.view import ObjectEntry
from objectselector.custom_palettes.mixing import base_color_adjustment, resolve
from objectselector.custom_palettes.recipe import Adjustment, PaletteRecipe
from objectselector.custom_palettes.ride_colors import RideColorTable
from objectselector.custom_palettes.samples import SAMPLES, SampleGroup
from objectselector.decisions.model import RestoreOutcome
from objectselector.desktop import reveal
from objectselector.errors import (
    CustomPaletteExistsError,
    CustomThemeExistsError,
    DestinationExistsError,
    IconNotMemberError,
    InvalidParkNameError,
    InvalidThemeDecisionError,
    NoFileManagerError,
    NoPictureError,
    NoRideColorsError,
    NotAdoptableError,
    NotAdoptablePaletteError,
    NotAPaletteError,
    NotRemovableError,
    NotThemeableError,
    ObjectLimitError,
    OutsideObjectFolderError,
    ParkFormatError,
    RemoteRevealError,
    SelectionExistsError,
    SelectorError,
    UnknownCustomPaletteError,
    UnknownCustomThemeError,
    UnknownObjectError,
    UnknownParkError,
    UnknownSelectionError,
)
from objectselector.export.injection import InjectionOptions
from objectselector.export.limits import OBJECT_LIMITS
from objectselector.export.settings import ExportSettings
from objectselector.graphics.colors import Color
from objectselector.graphics.palette import PALETTE_SIZE
from objectselector.graphics.water_palettes import WaterPalettes, standard_color
from objectselector.interface.glyphs import FontStyle
from objectselector.server import presenters
from objectselector.server.fonts import FontProvider
from objectselector.server.images import ImageProvider
from objectselector.server.live import LiveHub
from objectselector.server.ride_colors import RideColorProvider
from objectselector.server.schemas import (
    AdoptBody,
    BaseColorBody,
    CombineBody,
    CombineResult,
    CustomThemeItem,
    CustomThemeName,
    DecisionBody,
    DecisionsResult,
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
    ObjectDecisionsBody,
    ObjectDetail,
    ObjectListParameters,
    Page,
    PaletteCard,
    PaletteItem,
    PaletteKey,
    PaletteName,
    PalettePreviewBody,
    PaletteStart,
    ParkItem,
    ParkName,
    RemovalBody,
    RemovalResult,
    RemovedObject,
    ReversalsBody,
    RideFacets,
    SampleSprite,
    SelectionItem,
    SelectionName,
    Summary,
    ThemeCard,
    ThemeDecisionResult,
    ThemeDecisionsBody,
    ThemeDetail,
    ThemeListParameters,
)

logger = logging.getLogger(__name__)

PNG_TYPE: Final = "image/png"
LOCAL_HOSTS: Final = frozenset({"127.0.0.1", "::1", "localhost"})
FONT_TYPE: Final = "font/ttf"
IMAGE_CACHE_HEADER: Final = {"Cache-Control": "max-age=86400"}
ERROR_STATUS: Final[dict[type[SelectorError], int]] = {
    UnknownSelectionError: 404,
    UnknownObjectError: 404,
    UnknownParkError: 404,
    UnknownCustomThemeError: 404,
    UnknownCustomPaletteError: 404,
    NoPictureError: 404,
    RemoteRevealError: 403,
    NoFileManagerError: 501,
    NoRideColorsError: 404,
    SelectionExistsError: 409,
    CustomThemeExistsError: 409,
    CustomPaletteExistsError: 409,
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
    NotAdoptablePaletteError: 422,
    NotAPaletteError: 422,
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
    ride_colors: RideColorProvider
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
        folder = service.exports.parks.find(body.park).folder
        return ExportResult(
            path=str(outcome.destination),
            park=ParkFile(folder=folder, path=outcome.destination).identifier,
            written=not body.dry_run,
            exists=exists,
            outcomes=report.names,
            already_present=report.already_present,
            skipped=report.skipped,
            rides_exact=outcome.injection.rides_exact,
            tabs=outcome.tabs,
            palettes=outcome.palettes,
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

    @router.post("/decisions")
    def decide_objects(selection: int, body: ObjectDecisionsBody, client: EditorClient) -> DecisionsResult:
        keys = service.view.widened(body.keys, all_colors=body.all_colors)
        previous = service.decide_objects(selection, dict.fromkeys(keys, body.decision), origin=client)
        return DecisionsResult(previous=previous)

    @router.put("/{key:path}/decision")
    def decide_object(selection: int, key: str, body: ObjectDecisionBody, client: EditorClient) -> ObjectDecisionResult:
        keys = service.view.widened([key], all_colors=body.all_colors)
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
        previous = service.decide_themes(selection, {key: body.decision}, origin=client)
        snapshot = service.snapshot(selection)
        snapshot.view.theme(key)
        card = presenters.theme_card(snapshot.view, snapshot.state, key)
        return ThemeDecisionResult(theme=card, previous=previous[key])

    @router.post("/decisions")
    def decide_themes(selection: int, body: ThemeDecisionsBody, client: EditorClient) -> DecisionsResult:
        previous = service.decide_themes(selection, dict.fromkeys(body.keys, body.decision), origin=client)
        return DecisionsResult(previous=previous)

    @router.post("/restore")
    def restore_themes(selection: int, body: ReversalsBody, client: EditorClient) -> RestoreOutcome:
        return service.restore_themes(selection, body.reversals, origin=client)

    @router.get("/{key:path}")
    def get_theme(selection: int, key: str) -> ThemeDetail:
        snapshot = service.snapshot(selection)
        snapshot.view.theme(key)
        return presenters.theme_detail(snapshot.view, snapshot.state, key)

    return router


def custom_themes_router(service: EditorService) -> APIRouter:
    """Themes of yours, shared by every selection; each selection keeps or rejects them through ``themes_router``."""
    router = APIRouter(prefix="/api/custom-themes")
    builder = service.yours.themes

    def item(key: str) -> CustomThemeItem:
        return presenters.custom_theme_item(service.view, key)

    @router.get("")
    def list_custom_themes() -> list[CustomThemeItem]:
        view = service.view
        return [presenters.custom_theme_item(view, theme.key) for theme in view.custom_themes]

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
        previous = builder.change(key, body.keys, wanted=True, all_colors=body.all_colors, origin=client)
        return MembershipResult(theme=item(key), previous=previous)

    @router.post("/{key}/members/remove")
    def remove_members(key: str, body: MemberKeys, client: EditorClient) -> MembershipResult:
        previous = builder.change(key, body.keys, wanted=False, all_colors=body.all_colors, origin=client)
        return MembershipResult(theme=item(key), previous=previous)

    @router.post("/{key}/members/restore")
    def restore_members(key: str, body: MembershipReversalsBody, client: EditorClient) -> RestoreOutcome:
        return builder.restore(key, body.reversals, origin=client)

    @router.put("/{key}/icon")
    def set_icon(key: str, body: IconBody, client: EditorClient) -> CustomThemeItem:
        return item(builder.set_icon(key, body.icon, origin=client).key)

    return router


def palettes_router(service: EditorService) -> APIRouter:
    """Palettes: every selection's list of them with its decisions, and the palettes of yours that all selections
    share."""
    router = APIRouter(prefix="/api")
    builder = service.yours.palettes

    @router.get("/selections/{selection}/palettes")
    def list_palettes(selection: int) -> list[PaletteCard]:
        snapshot = service.snapshot(selection)
        stored = {palette.key: palette for palette in builder.palettes()}
        return [
            presenters.palette_card(snapshot.view, snapshot.state, key, stored) for key in palette_keys(snapshot.view)
        ]

    @router.post("/palettes", status_code=201)
    def create_palette(body: PaletteStart, client: EditorClient) -> PaletteItem:
        return presenters.palette_item(builder.create(body.start, origin=client))

    @router.post("/palettes/copy", status_code=201)
    def copy_palette(body: PaletteKey, client: EditorClient) -> PaletteItem:
        return presenters.palette_item(builder.copy(body.key, origin=client))

    @router.post("/palettes/adopt", status_code=201)
    def adopt_palette(body: PaletteKey, client: EditorClient) -> PaletteItem:
        return presenters.palette_item(builder.adopt(body.key, origin=client))

    @router.post("/palettes/{key}/preview")
    def preview_palette(key: str, body: PalettePreviewBody) -> WaterPalettes:
        return resolve(builder.palette(key).start, body.recipe)

    @router.post("/palettes/{key}/base-color")
    def base_color(key: str, body: BaseColorBody) -> Adjustment:
        return base_color_adjustment(builder.palette(key).start, body.recipe, body.target, body.color)

    @router.patch("/palettes/{key}")
    def rename_palette(key: str, body: PaletteName, client: EditorClient) -> PaletteItem:
        return presenters.palette_item(builder.rename(key, body.name, origin=client))

    @router.put("/palettes/{key}/recipe")
    def save_recipe(key: str, body: PaletteRecipe, client: EditorClient) -> PaletteItem:
        return presenters.palette_item(builder.save_recipe(key, body, origin=client))

    @router.delete("/palettes/{key}", status_code=204)
    def delete_palette(key: str, client: EditorClient) -> None:
        builder.delete(key, origin=client)

    return router


def previews_router(service: EditorService, images: ImageProvider, ride_colors: RideColorProvider) -> APIRouter:
    """What the editor paints with any palette to preview it: pictures in palette indices and the ride colors."""
    router = APIRouter(prefix="/api/palettes")

    def sample(entry: ObjectEntry, group: SampleGroup) -> SampleSprite | None:
        picture = images.picture(entry.path)
        return presenters.sample_sprite(entry, group, picture) if picture is not None else None

    @router.get("/standard")
    def standard_palette() -> list[Color]:
        """All 256 colors of the game's standard palette, which a water object's colors are laid over."""
        return [standard_color(index) for index in range(PALETTE_SIZE)]

    @router.get("/ride-colors")
    def ride_color_table() -> RideColorTable:
        table = ride_colors.table()
        if table is None:
            raise NoRideColorsError()
        return table

    @router.get("/samples")
    def list_samples() -> list[SampleSprite]:
        view = service.view
        found = [sample(view.objects[item.key], item.group) for item in SAMPLES if item.key in view.objects]
        return [item for item in found if item is not None]

    @router.get("/samples/{key:path}")
    def get_sample(key: str) -> SampleSprite:
        entry = service.view.object(key)
        found = sample(entry, SampleGroup.SCENERY)
        if found is None:
            raise NoPictureError(entry.name)
        return found

    return router


def library_router(service: EditorService) -> APIRouter:
    router = APIRouter(prefix="/api/library")

    @router.post("/removals")
    def remove_from_library(body: RemovalBody, client: EditorClient) -> RemovalResult:
        quarantine = str(service.removals.quarantine_directory)
        if body.dry_run:
            plan = service.removal_plan(body.keys, body.scope)
            return RemovalResult(
                objects=[RemovedObject(key=entry.key, name=entry.name) for entry in plan.entries],
                files=sum(len(entry.files) for entry in plan.entries),
                staying=plan.staying,
                quarantine=quarantine,
            )
        outcome = service.remove_from_library(body.keys, body.scope, origin=client)
        return RemovalResult(
            objects=[RemovedObject(key=removal.key, name=removal.name) for removal in outcome.removals],
            files=sum(len(removal.files) for removal in outcome.removals),
            staying=outcome.staying,
            quarantine=quarantine,
        )

    return router


def files_router(service: EditorService, images: ImageProvider) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/parks")
    def list_parks() -> list[ParkItem]:
        return [
            ParkItem(identifier=park.identifier, folder=park.folder, name=park.path.name)
            for park in service.exports.parks.listing()
        ]

    @router.post("/parks/reveal", status_code=204)
    def reveal_park(body: ParkName, request: Request) -> None:
        """Opens the folder of a listed park on the computer running the editor, which only that computer sees."""
        if request.client is None or request.client.host not in LOCAL_HOSTS:
            raise RemoteRevealError()
        reveal(service.exports.parks.find(body.park).path)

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

    @app.exception_handler(RequestValidationError)
    async def log_refused_request(request: Request, error: RequestValidationError) -> JSONResponse:
        """Logs requests the editor itself sent malformed, which the page leaves unmentioned."""
        logger.warning("Refused %s %s: %s", request.method, request.url.path, error.errors())
        return await request_validation_exception_handler(request, error)

    @app.websocket("/api/live")
    async def live(socket: WebSocket) -> None:
        await context.live.serve(socket)

    app.include_router(selections_router(context.service))
    app.include_router(exports_router(context.service))
    app.include_router(objects_router(context.service))
    app.include_router(themes_router(context.service))
    app.include_router(custom_themes_router(context.service))
    app.include_router(previews_router(context.service, context.images, context.ride_colors))
    app.include_router(palettes_router(context.service))
    app.include_router(library_router(context.service))
    app.include_router(files_router(context.service, context.images))
    app.include_router(interface_router(context.fonts))
    mount_web(app, web_directory)
    return app
