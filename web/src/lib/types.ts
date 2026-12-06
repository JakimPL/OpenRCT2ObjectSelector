export type ObjectType =
  | "ride"
  | "scenery_small"
  | "scenery_large"
  | "scenery_wall"
  | "footpath_banner"
  | "footpath_legacy"
  | "footpath_item"
  | "scenery_group"
  | "park_entrance"
  | "water"
  | "scenario_meta"
  | "terrain_surface"
  | "terrain_edge"
  | "station"
  | "music"
  | "footpath_surface"
  | "footpath_railings"
  | "audio"
  | "peep_names"
  | "peep_animations"
  | "climate";

export type Decision = "keep" | "reject" | "undecided";
export type ThemeDecision = "keep" | "reject";
export type State = "keep" | "reject" | "undecided";
export type Origin = "own" | "theme" | "none";
export type Severity = "critical" | "major" | "minor" | "note";
export type IssueCode =
  | "unreadable"
  | "unsupported"
  | "missing_images"
  | "missing_views"
  | "same_in_every_rotation"
  | "tiny"
  | "stray_pixels"
  | "flickering_colors"
  | "noisy"
  | "no_name"
  | "no_preview"
  | "missing_car_images"
  | "unknown_ride_type";
export type StatusFilter = "all" | "undecided" | "kept" | "rejected" | "partly";
export type ThemeFilter = "all" | "with_theme" | "without_theme";
export type SourceFilter = "all" | "built_in" | "custom" | "yours";
/** Where a theme comes from: shipped with OpenRCT2, added to the object folder, or made by you. */
export type ThemeSource = "built_in" | "custom" | "yours";
export type ObjectSort = "name" | "theme" | "author" | "colors" | "quality" | "ride_type";
export type ThemeSort = "name" | "size";

export interface Selection {
  identifier: number;
  name: string;
}

export interface Page<Item> {
  total: number;
  offset: number;
  items: Item[];
}

export interface ObjectCard {
  key: string;
  name: string;
  object_type: ObjectType;
  thumbnail: string | null;
  colors: number;
  files: number;
  issues: IssueCode[];
  own: Decision | null;
  state: State;
  origin: Origin;
  mixed: boolean;
  themes: number;
  caption: string | null;
  ride_type: string | null;
  /** Whether what the card shows holds an object the user added, so it can leave the library. */
  removable: boolean;
}

export interface FileItem {
  identifier: string;
  path: string;
  file_format: "dat" | "parkobj" | "json";
  source: "custom" | "built_in";
  used: boolean;
}

export interface ThemeLink {
  key: string;
  name: string;
  source: ThemeSource;
  decision: ThemeDecision | null;
}

export interface Issue {
  code: IssueCode;
  severity: Severity;
  message: string;
}

export type Listing = Exclude<ObjectType, "scenery_group" | "scenario_meta" | "audio" | "peep_names" | "peep_animations" | "climate"> | "shop";
export type ListingGroup = "scenery" | "rides" | "paths" | "land" | "park";
export type RideCategory = "transport" | "gentle" | "roller_coaster" | "thrill" | "water" | "shop";

export interface ListingCount {
  listing: Listing;
  group: ListingGroup;
  object_type: ObjectType;
  themeable: boolean;
  objects: number;
  sets: number;
  kept: number;
}

export interface RideFacets {
  categories: { category: RideCategory; objects: number }[];
  ride_types: { identifier: string; name: string; category: RideCategory; objects: number }[];
  shop_items: { identifier: string; name: string; objects: number }[];
}

export type ViewRole = "preview" | "rotation" | "icon" | "path" | "queue" | "railings" | "car";

export interface ObjectViewItem {
  url: string;
  role: ViewRole;
  number: number;
}

export type PartKind = "path" | "queue" | "railings";

export interface PartMatch {
  kind: PartKind;
  total: number;
  objects: ObjectCard[];
}

export interface ObjectDetail {
  key: string;
  name: string;
  object_type: ObjectType;
  authors: string[];
  description: string;
  themeable: boolean;
  views: ObjectViewItem[];
  own: Decision | null;
  state: State;
  origin: Origin;
  colors: ObjectCard[];
  files: FileItem[];
  neighbors: ObjectCard[];
  same_look: PartMatch[];
  issues: Issue[];
  themes: ThemeLink[];
  removable: boolean;
}

export interface ThemeCard {
  key: string;
  name: string;
  icon: string | null;
  source: ThemeSource;
  members: number;
  type_counts: Partial<Record<ObjectType, number>>;
  preview: string[];
  decision: ThemeDecision | null;
  kept_members: number;
  own_choices: number;
  shared_members: number;
  members_with_issues: number;
  /** Whether the theme itself is an object the user added. */
  removable: boolean;
  /** How many of its objects the user added, and so could leave the library with it. */
  custom_members: number;
  /** Whether the user made this theme, so its name and objects can change. */
  editable: boolean;
  /** Whether the theme came from Object Selector on another computer, so it can become a theme of yours. */
  adoptable: boolean;
}

/** A theme of yours, shared by every selection; ``members`` lists the objects the catalog holds. */
export interface CustomThemeItem {
  key: string;
  name: string;
  /** The member whose picture stands for the theme, or ``null`` before it has members. */
  icon: string | null;
  icon_url: string | null;
  members: string[];
}

/** The changed theme, and who was a member before, so the change can be undone. */
export interface MembershipResult {
  theme: CustomThemeItem;
  previous: Record<string, boolean>;
}

/** Puts an object back in or out of a theme while it is still where the undone change left it. */
export interface MembershipReversal {
  restore: boolean;
  expected: boolean;
}

export interface ObjectDecisionResult {
  detail: ObjectDetail;
  previous: Record<string, Decision | null>;
}

/** The decisions a change for several objects or themes replaced, for its undo. */
export interface DecisionsResult<Value extends Decision = Decision> {
  previous: Record<string, Value | null>;
}

export interface ThemeDecisionResult {
  theme: ThemeCard;
  previous: ThemeDecision | null;
}

/** Puts back ``restore`` while the current decision is still ``expected``, the one this page saved. */
export interface Reversal<Value extends Decision = Decision> {
  restore: Value | null;
  expected: Value | null;
}

export interface RestoreOutcome {
  restored: string[];
  skipped: string[];
}

export type ChangeKind =
  | "objects"
  | "themes"
  | "selections"
  | "export_settings"
  | "library"
  | "custom_themes"
  | "custom_palettes";

/** What one removal takes out of the library: one object, its color set, or a theme with its custom objects. */
export type RemovalScope = "object" | "color_set" | "theme_and_objects";

export interface RemovalResult {
  objects: { key: string; name: string }[];
  files: number;
  /** How many of the named objects ship with OpenRCT2 and stay in the library. */
  staying: number;
  quarantine: string;
}

export interface ChangeMessage {
  type: "change";
  revision: number;
  kind: ChangeKind;
  selection: number;
  keys: string[];
  origin: string;
}

export interface HeartbeatMessage {
  type: "heartbeat";
  revision: number;
  instance: string;
}

export type LiveMessage = ChangeMessage | HeartbeatMessage;

/** An object in the theme under review, with how many other kept themes contain it. */
export interface ThemeMember extends ObjectCard {
  other_kept_themes: number;
}

export interface ThemeDetail {
  theme: ThemeCard;
  members: ThemeMember[];
}

export interface TypeCount {
  object_type: ObjectType;
  objects: number;
  sets: number;
  kept: number;
  limit: number;
}

export interface ProblemCount {
  code: IssueCode;
  message: string;
  count: number;
}

export interface Summary {
  types: TypeCount[];
  listings: ListingCount[];
  problems: ProblemCount[];
  extra_copies: number;
  damaged_files: number;
  themes: number;
  decided_themes: number;
  sets: number;
  decided_sets: number;
}

export type NewRides = "available" | "research";
export type UnusedUndecided = "keep" | "remove";
export type UsedUndecided = "leave" | "passive";
export type KeptPassive = "leave" | "buildable";
export type Outcome =
  | "added"
  | "replaced"
  | "removed"
  | "made_passive"
  | "made_buildable"
  | "conflict"
  | "protected"
  | "not_replaced"
  | "over_limit"
  | "old_path";

export interface ExportOptions {
  new_rides: NewRides;
  unused_undecided: UnusedUndecided;
  used_undecided: UsedUndecided;
  kept_passive: KeptPassive;
}

/** How a selection was last set up for export; every person working on the selection shares it. */
export interface ExportSettings extends ExportOptions {
  name: string;
  park: string;
}

export interface ExportRequest extends ExportSettings {
  overwrite: boolean;
  dry_run: boolean;
}

export interface ExportResult {
  path: string;
  /** The written park as the park list names it, for showing it in a folder. */
  park: string;
  written: boolean;
  exists: boolean;
  outcomes: Partial<Record<Outcome, string[]>>;
  already_present: number;
  skipped: number;
  rides_exact: boolean;
  /** Themes of yours whose game tab the export writes, or wrote. */
  tabs: string[];
  /** Palettes of yours the export installs, or installed, as water objects. */
  palettes: string[];
}

export type MissingMembers = "reject" | "theme" | "undecided";
export type Take = "loaded" | "in_use";
export type PassiveObjects = "undecided" | "keep";

export interface ImportOptions {
  missing_members: MissingMembers;
  take: Take;
  passive_objects: PassiveObjects;
}
export type Operation = "union" | "intersection" | "difference" | "symmetric_difference";

export interface ParkItem {
  identifier: string;
  folder: string;
  name: string;
}

export interface ImportReport {
  kept_themes: number;
  kept_objects: number;
  inherited_objects: number;
  missing_members: number;
  unknown: string[];
  in_use: number;
  passive: number;
  skipped_unused: number;
  rides_exact: boolean;
}

export interface ImportResult {
  selection: Selection;
  report: ImportReport;
}

export interface KeptCount {
  object_type: ObjectType;
  kept: number;
  limit: number;
}

export interface CombineResult {
  selection: Selection | null;
  kept: KeptCount[];
  themes: number;
}

export interface ObjectQuery {
  listing: Listing;
  text: string;
  by_set: boolean;
  status: StatusFilter;
  theme: ThemeFilter;
  problem: IssueCode | null;
  sort: ObjectSort;
  category: RideCategory | null;
  ride_type: string | null;
  sells: string | null;
  group_by_ride_type: boolean;
}

export interface ThemeQuery {
  text: string;
  source: SourceFilter;
  status: StatusFilter;
  contains: ObjectType | null;
  sort: ThemeSort;
}

/** A color as red, green and blue, each from 0 to 255. */
export type Color = [number, number, number];

/** Every color a palette gives the game: game indices 10 to 245, then waves and sparkles in three weathers. */
export interface WaterPalettes {
  general: Color[];
  waves: Color[][];
  sparkles: Color[][];
  allow_ducks: boolean;
}

/** The five sliders shared by the whole palette, every ramp and both water sets. */
export interface Adjustment {
  hue: number;
  saturation: number;
  lightness: number;
  contrast: number;
  warmth: number;
}

export type AdjustmentField = keyof Adjustment;

/** The sliders of one ramp or water set, and the shades set by hand, keyed by position, darkest first. */
export interface Layer {
  adjustment: Adjustment;
  pins: Record<string, Color>;
}

export type WaterSet = "waves" | "sparkles";

/** Every edit a palette of yours makes to the palette it started from. */
export interface PaletteRecipe {
  whole: Adjustment;
  ramps: Record<string, Layer>;
  /** Hand-set colors outside the ramps, keyed by game palette index. */
  other: Record<string, Color>;
  waves: Layer;
  sparkles: Layer;
  automatic_weather: boolean;
  allow_ducks: boolean;
}

/** What only a palette of yours has: the palette it started from and the edits on top of it. */
export interface YourPalette {
  start_name: string;
  start: WaterPalettes;
  recipe: PaletteRecipe;
}

export type PaletteSource = "built_in" | "custom" | "yours";

export interface PaletteCard {
  key: string;
  name: string;
  source: PaletteSource;
  authors: string[];
  /** Whether someone exported this palette with Object Selector, so it can become a palette of yours. */
  adoptable: boolean;
  own: Decision | null;
  state: State;
  origin: Origin;
  palettes: WaterPalettes;
  yours: YourPalette | null;
}

export interface PaletteItem {
  key: string;
  name: string;
  yours: YourPalette;
  palettes: WaterPalettes;
}

export type SampleGroup = "land" | "scenery" | "ride";

/** A picture in game palette indices, one byte per pixel in base64; index 0 is transparent. */
export interface SampleSprite {
  key: string;
  name: string;
  group: SampleGroup;
  width: number;
  height: number;
  pixels: string;
}

/** A ride and scenery color: its game identifier and the 12 palette indices of its shades, darkest first. */
export interface RideColor {
  color: number;
  identifier: string;
  shades: number[];
}

/** The 32 original colors in the game's order, between two wings of the 40 colors OpenRCT2 added. */
export interface RideColorTable {
  left: RideColor[];
  original: RideColor[];
  right: RideColor[];
}
