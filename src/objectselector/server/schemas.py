from typing import Annotated, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, computed_field

from objectselector.browse.changes import ChangeKind
from objectselector.browse.combining import Operation
from objectselector.browse.importing import ImportReport, MissingMembers, PassiveObjects, Take
from objectselector.browse.listings import Listing, ListingGroup
from objectselector.browse.palettes import PaletteSource
from objectselector.browse.queries import ObjectSort, SourceFilter, StatusFilter, ThemeFilter, ThemeSort
from objectselector.browse.view import ThemeSource
from objectselector.catalog.record import FileFormat, PartKind, SourceKind, ViewRole
from objectselector.custom_palettes.recipe import CHANNEL_MAXIMUM, PaletteRecipe, WaterSet
from objectselector.custom_palettes.samples import SampleGroup
from objectselector.custom_themes.model import MembershipReversal
from objectselector.decisions.model import Decision, Origin, Reversal, State
from objectselector.export.injection import KeptPassive, NewRides, Outcome, UnusedUndecided, UsedUndecided
from objectselector.graphics.palette import RAMP_COUNT
from objectselector.graphics.water_palettes import WaterPalettes
from objectselector.library.model import RemovalScope
from objectselector.objects.rides import RideCategory
from objectselector.objects.types import ObjectType
from objectselector.quality.report import IssueCode, Severity

PAGE_SIZE: Final = 200
MAXIMUM_PAGE_SIZE: Final = 2000


class Schema(BaseModel):
    model_config = ConfigDict(frozen=True)


class PageParameters(Schema):
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=PAGE_SIZE, ge=1, le=MAXIMUM_PAGE_SIZE)


class ObjectListParameters(PageParameters):
    """Query string of the object list; ``by_set`` shows one card per color set."""

    listing: Listing
    text: str = ""
    by_set: bool = True
    status: StatusFilter = StatusFilter.ALL
    theme: ThemeFilter = ThemeFilter.ALL
    problem: IssueCode | None = None
    sort: ObjectSort = ObjectSort.NAME
    category: RideCategory | None = None
    ride_type: str | None = None
    sells: str | None = None
    group_by_ride_type: bool = False


class ThemeListParameters(PageParameters):
    text: str = ""
    source: SourceFilter = SourceFilter.ALL
    status: StatusFilter = StatusFilter.ALL
    contains: ObjectType | None = None
    sort: ThemeSort = ThemeSort.NAME


class SelectionItem(Schema):
    identifier: int
    name: str


class SelectionName(Schema):
    name: str


type ThemeName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CustomThemeName(Schema):
    name: ThemeName


type Channel = Annotated[int, Field(ge=0, le=CHANNEL_MAXIMUM)]
type Ramp = Annotated[int, Field(ge=0, lt=RAMP_COUNT)]


class PaletteName(Schema):
    name: ThemeName


class PaletteStart(Schema):
    """The palette a new palette of yours starts from: any water object, a palette of yours included."""

    start: str


class PaletteKey(Schema):
    key: str


class YourPalette(Schema):
    """What only a palette of yours has: the palette it started from and the edits on top of it."""

    start_name: str
    start: WaterPalettes
    recipe: PaletteRecipe


class PaletteCard(Schema):
    """One palette as the Colors tab shows it, with its finished colors and the selection's decision on it.

    ``adoptable`` marks a palette someone exported with the selector, which can become a palette of yours.
    """

    key: str
    name: str
    source: PaletteSource
    authors: list[str]
    adoptable: bool
    own: Decision | None
    state: State
    origin: Origin
    palettes: WaterPalettes
    yours: YourPalette | None


class PaletteItem(Schema):
    """A palette of yours after a change, with the colors its recipe makes."""

    key: str
    name: str
    yours: YourPalette
    palettes: WaterPalettes


class PalettePreviewBody(Schema):
    """Edits to try on a palette of yours; nothing is saved."""

    recipe: PaletteRecipe


class BaseColorBody(Schema):
    """Asks for the slider values that give a ramp or water set's middle shade the color ``color``."""

    recipe: PaletteRecipe
    target: Ramp | WaterSet
    color: tuple[Channel, Channel, Channel]


class SampleSprite(Schema):
    """A picture drawn with game palette indices, so the editor can paint it with any palette.

    ``pixels`` holds one byte per pixel, row by row, in base64; index 0 is transparent.
    """

    key: str
    name: str
    group: SampleGroup
    width: int
    height: int
    pixels: str


class CustomThemeItem(Schema):
    """A theme of yours as every selection shares it; ``members`` lists the objects the catalog holds."""

    key: str
    name: str
    icon: str | None
    icon_url: str | None
    members: list[str]


class MemberKeys(Schema):
    """Objects to add to or remove from a theme; ``all_colors`` takes every color of each object's set."""

    keys: list[str] = Field(min_length=1)
    all_colors: bool


class MembershipResult(Schema):
    """The changed theme, and who was a member before, so the editor can undo the change."""

    theme: CustomThemeItem
    previous: dict[str, bool]


class MembershipReversalsBody(Schema):
    reversals: dict[str, MembershipReversal]


class AdoptBody(Schema):
    """A scenery group the selector exported, to take over as a theme of yours."""

    key: str


class IconBody(Schema):
    """The member whose picture stands for the theme, or ``None`` for the first member."""

    icon: str | None


class ParkItem(Schema):
    identifier: str
    folder: str
    name: str


class CombineBody(Schema):
    """Two selections, an operation and a name; ``dry_run`` only previews the result."""

    first: int
    second: int
    operation: Operation
    name: str
    dry_run: bool


class KeptCount(Schema):
    object_type: ObjectType
    kept: int
    limit: int


class CombineResult(Schema):
    selection: SelectionItem | None
    kept: list[KeptCount]
    themes: int


class ImportBody(Schema):
    name: str
    park: str
    missing_members: MissingMembers
    take: Take
    passive_objects: PassiveObjects


class ImportResult(Schema):
    selection: SelectionItem
    report: ImportReport


class DecisionBody(Schema):
    """A decision to store; ``None`` clears it so the object follows its themes again."""

    decision: Decision | None


class ObjectDecisionBody(Schema):
    decision: Decision | None
    all_colors: bool


class ObjectDecisionsBody(Schema):
    """One decision for several objects at once; ``all_colors`` takes every color of each object's set."""

    keys: list[str] = Field(min_length=1)
    decision: Decision | None
    all_colors: bool


class ThemeDecisionsBody(Schema):
    """One decision for several themes at once; ``None`` clears it."""

    keys: list[str] = Field(min_length=1)
    decision: Decision | None


class DecisionsResult(Schema):
    """The decisions a change replaced, so the editor can undo it."""

    previous: dict[str, Decision | None]


class ReversalsBody(Schema):
    """Decisions an undo puts back, each with the decision it expects to replace."""

    reversals: dict[str, Reversal]


class ChangeMessage(Schema):
    """Tells every open editor page about a saved change."""

    type: Literal["change"] = "change"
    revision: int
    kind: ChangeKind
    selection: int
    keys: list[str]
    origin: str


class HeartbeatMessage(Schema):
    """Sent to every open editor page every few seconds, and once as soon as a page connects."""

    type: Literal["heartbeat"] = "heartbeat"
    revision: int
    instance: str


class Issue(Schema):
    code: IssueCode
    severity: Severity
    message: str


class ObjectCard(Schema):
    """One tile in a grid: a color set, or a single object when sets are split."""

    key: str
    name: str
    object_type: ObjectType
    thumbnail: str | None
    colors: int
    files: int
    issues: list[IssueCode]
    own: Decision | None
    state: State
    origin: Origin
    mixed: bool
    themes: int
    caption: str | None
    ride_type: str | None
    removable: bool


class Page[Item](Schema):
    total: int
    offset: int
    items: list[Item]


class FileItem(Schema):
    identifier: str
    path: str
    file_format: FileFormat
    source: SourceKind
    used: bool


class ThemeLink(Schema):
    key: str
    name: str
    source: ThemeSource
    decision: Decision | None


class ViewItem(Schema):
    url: str
    role: ViewRole
    number: int


class PartMatch(Schema):
    kind: PartKind
    total: int
    objects: list[ObjectCard]


class ObjectDetail(Schema):
    key: str
    name: str
    object_type: ObjectType
    authors: list[str]
    description: str
    themeable: bool
    views: list[ViewItem]
    own: Decision | None
    state: State
    origin: Origin
    colors: list[ObjectCard]
    files: list[FileItem]
    neighbors: list[ObjectCard]
    same_look: list[PartMatch]
    issues: list[Issue]
    themes: list[ThemeLink]
    removable: bool


class ThemeCard(Schema):
    key: str
    name: str
    icon: str | None
    source: ThemeSource
    members: int
    type_counts: dict[ObjectType, int]
    preview: list[str]
    decision: Decision | None
    kept_members: int
    own_choices: int
    shared_members: int
    members_with_issues: int
    removable: bool
    custom_members: int
    adoptable: bool

    @computed_field  # type: ignore[prop-decorator]
    @property
    def editable(self) -> bool:
        """Whether the user made this theme, so its name and objects can change."""
        return self.source == ThemeSource.YOURS


class ObjectDecisionResult(Schema):
    detail: ObjectDetail
    previous: dict[str, Decision | None]


class ThemeDecisionResult(Schema):
    theme: ThemeCard
    previous: Decision | None


class ThemeMember(ObjectCard):
    """An object in the theme under review; ``other_kept_themes`` counts the other kept themes that contain it."""

    other_kept_themes: int


class ThemeDetail(Schema):
    theme: ThemeCard
    members: list[ThemeMember]


class TypeCount(Schema):
    object_type: ObjectType
    objects: int
    sets: int
    kept: int
    limit: int


class ListingCount(Schema):
    """One entry of the list of object kinds, with how many objects it holds and how many are kept."""

    listing: Listing
    group: ListingGroup
    object_type: ObjectType
    themeable: bool
    objects: int
    sets: int
    kept: int


class CategoryCount(Schema):
    category: RideCategory
    objects: int


class RideTypeCount(Schema):
    identifier: str
    name: str
    category: RideCategory
    objects: int


class ShopItemCount(Schema):
    identifier: str
    name: str
    objects: int


class RideFacets(Schema):
    """What the catalog's rides can be narrowed by: categories and ride types of rides, wares of stalls."""

    categories: list[CategoryCount]
    ride_types: list[RideTypeCount]
    shop_items: list[ShopItemCount]


class ProblemCount(Schema):
    code: IssueCode
    message: str
    count: int


class Summary(Schema):
    types: list[TypeCount]
    listings: list[ListingCount]
    problems: list[ProblemCount]
    extra_copies: int
    damaged_files: int
    themes: int
    decided_themes: int
    sets: int
    decided_sets: int


class ExportBody(Schema):
    """An export request; ``dry_run`` asks for the account of changes only."""

    name: str
    park: str
    overwrite: bool
    dry_run: bool
    new_rides: NewRides
    unused_undecided: UnusedUndecided
    used_undecided: UsedUndecided
    kept_passive: KeptPassive


class ExportResult(Schema):
    """What an export did or would do: object names per outcome, and whether the file was written.

    ``park`` names the written park the way the park list does, so the editor can ask to show it in a folder.
    """

    path: str
    park: str
    written: bool
    exists: bool
    outcomes: dict[Outcome, list[str]]
    already_present: int
    skipped: int
    rides_exact: bool
    tabs: list[str]
    palettes: list[str]


class ParkName(Schema):
    park: str


class ErrorBody(Schema):
    message: str


class RemovalBody(Schema):
    """A request to take the objects of one or more cards out of the library; ``dry_run`` asks only what would go."""

    keys: list[str] = Field(min_length=1)
    scope: RemovalScope
    dry_run: bool


class RemovedObject(Schema):
    key: str
    name: str


class RemovalResult(Schema):
    """What a removal takes out of the library, or would take with ``dry_run``, and where the files go.

    ``staying`` counts the named objects that ship with OpenRCT2 and stay in the library.
    """

    objects: list[RemovedObject]
    files: int
    staying: int
    quarantine: str
