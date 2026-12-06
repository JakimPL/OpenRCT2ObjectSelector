import { CLIENT_HEADER, CLIENT_ID } from "./client";
import type {
  CombineResult,
  CustomThemeItem,
  Decision,
  DecisionsResult,
  ExportRequest,
  ExportResult,
  ExportSettings,
  ImportResult,
  ImportOptions,
  MembershipResult,
  MembershipReversal,
  ObjectCard,
  Adjustment,
  Color,
  PaletteCard,
  PaletteItem,
  PaletteRecipe,
  RideColorTable,
  SampleSprite,
  WaterPalettes,
  WaterSet,
  ObjectDecisionResult,
  ObjectDetail,
  ObjectQuery,
  Operation,
  Page,
  ParkItem,
  RemovalResult,
  RemovalScope,
  RestoreOutcome,
  Reversal,
  RideFacets,
  Selection,
  Summary,
  ThemeCard,
  ThemeDecision,
  ThemeDecisionResult,
  ThemeDetail,
  ThemeQuery,
} from "./types";

/** A request the server refused; ``status`` is the HTTP status, 404 for something that no longer exists. */
/** A refused request. ``explained`` tells whether the editor gave a reason a person can read and act on. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly explained: boolean,
  ) {
    super(message);
  }
}

export const NOT_FOUND = 404;

type QueryValue = string | number | boolean | null;

function queryString(parameters: Record<string, QueryValue>): string {
  const search = new URLSearchParams();
  for (const [name, value] of Object.entries(parameters)) {
    if (value !== null && value !== "") search.set(name, String(value));
  }
  return search.toString();
}

async function request<Result>(path: string, init: RequestInit = {}): Promise<Result> {
  const headers: Record<string, string> = { [CLIENT_HEADER]: CLIENT_ID };
  if (init.body) headers["Content-Type"] = "application/json";
  const response = await fetch(path, { ...init, headers });
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const explained = body !== null && typeof body === "object" && "message" in body;
    throw new ApiError(explained ? String(body.message) : response.statusText, response.status, explained);
  }
  if (response.status === 204) return undefined as Result;
  return (await response.json()) as Result;
}

const encodeKey = (key: string): string => encodeURIComponent(key);
const base = (selection: number): string => `/api/selections/${selection}`;
const yours = (key: string): string => `/api/custom-themes/${encodeKey(key)}`;
const palette = (key: string): string => `/api/palettes/${encodeKey(key)}`;

export const api = {
  selections: () => request<Selection[]>("/api/selections"),
  createSelection: (name: string) =>
    request<Selection>("/api/selections", { method: "POST", body: JSON.stringify({ name }) }),
  renameSelection: (selection: number, name: string) =>
    request<Selection>(base(selection), { method: "PATCH", body: JSON.stringify({ name }) }),
  duplicateSelection: (selection: number, name: string) =>
    request<Selection>(`${base(selection)}/duplicate`, { method: "POST", body: JSON.stringify({ name }) }),
  deleteSelection: (selection: number) => request<void>(base(selection), { method: "DELETE" }),
  parks: () => request<ParkItem[]>("/api/parks"),
  revealPark: (park: string) => request<void>("/api/parks/reveal", { method: "POST", body: JSON.stringify({ park }) }),
  importSelection: (name: string, park: string, options: ImportOptions) =>
    request<ImportResult>("/api/selections/import", {
      method: "POST",
      body: JSON.stringify({ name, park, ...options }),
    }),
  combine: (first: number, second: number, operation: Operation, name: string, dryRun: boolean) =>
    request<CombineResult>("/api/selections/combine", {
      method: "POST",
      body: JSON.stringify({ first, second, operation, name, dry_run: dryRun }),
    }),
  summary: (selection: number) => request<Summary>(`${base(selection)}/summary`),
  objects: (selection: number, query: ObjectQuery, offset: number, limit: number) =>
    request<Page<ObjectCard>>(`${base(selection)}/objects?${queryString({ ...query, offset, limit })}`),
  object: (selection: number, key: string) => request<ObjectDetail>(`${base(selection)}/objects/${encodeKey(key)}`),
  decideObject: (selection: number, key: string, decision: Decision | null, allColors: boolean) =>
    request<ObjectDecisionResult>(`${base(selection)}/objects/${encodeKey(key)}/decision`, {
      method: "PUT",
      body: JSON.stringify({ decision, all_colors: allColors }),
    }),
  themes: (selection: number, query: ThemeQuery, offset: number, limit: number) =>
    request<Page<ThemeCard>>(`${base(selection)}/themes?${queryString({ ...query, offset, limit })}`),
  theme: (selection: number, key: string) => request<ThemeDetail>(`${base(selection)}/themes/${encodeKey(key)}`),
  restoreObjects: (selection: number, reversals: Record<string, Reversal>) =>
    request<RestoreOutcome>(`${base(selection)}/objects/restore`, {
      method: "POST",
      body: JSON.stringify({ reversals }),
    }),
  decideObjects: (selection: number, keys: string[], decision: Decision | null, allColors: boolean) =>
    request<DecisionsResult>(`${base(selection)}/objects/decisions`, {
      method: "POST",
      body: JSON.stringify({ keys, decision, all_colors: allColors }),
    }),
  restoreThemes: (selection: number, reversals: Record<string, Reversal<ThemeDecision>>) =>
    request<RestoreOutcome>(`${base(selection)}/themes/restore`, {
      method: "POST",
      body: JSON.stringify({ reversals }),
    }),
  decideThemes: (selection: number, keys: string[], decision: ThemeDecision | null) =>
    request<DecisionsResult<ThemeDecision>>(`${base(selection)}/themes/decisions`, {
      method: "POST",
      body: JSON.stringify({ keys, decision }),
    }),
  decideTheme: (selection: number, key: string, decision: ThemeDecision | null) =>
    request<ThemeDecisionResult>(`${base(selection)}/themes/${encodeKey(key)}/decision`, {
      method: "PUT",
      body: JSON.stringify({ decision }),
    }),
  removeFromLibrary: (keys: string[], scope: RemovalScope, dryRun: boolean) =>
    request<RemovalResult>("/api/library/removals", {
      method: "POST",
      body: JSON.stringify({ keys, scope, dry_run: dryRun }),
    }),
  rideFacets: () => request<RideFacets>("/api/rides"),
  exportSettings: (selection: number) => request<ExportSettings | null>(`${base(selection)}/export/settings`),
  saveExportSettings: (selection: number, settings: ExportSettings) =>
    request<void>(`${base(selection)}/export/settings`, { method: "PUT", body: JSON.stringify(settings) }),
  exportPark: (selection: number, body: ExportRequest) =>
    request<ExportResult>(`${base(selection)}/export`, { method: "POST", body: JSON.stringify(body) }),
  customThemes: () => request<CustomThemeItem[]>("/api/custom-themes"),
  createCustomTheme: (name: string) =>
    request<CustomThemeItem>("/api/custom-themes", { method: "POST", body: JSON.stringify({ name }) }),
  adoptCustomTheme: (key: string) =>
    request<CustomThemeItem>("/api/custom-themes/adopt", { method: "POST", body: JSON.stringify({ key }) }),
  renameCustomTheme: (key: string, name: string) =>
    request<CustomThemeItem>(yours(key), { method: "PATCH", body: JSON.stringify({ name }) }),
  deleteCustomTheme: (key: string) => request<void>(yours(key), { method: "DELETE" }),
  addMembers: (key: string, keys: string[], allColors: boolean) =>
    request<MembershipResult>(`${yours(key)}/members/add`, {
      method: "POST",
      body: JSON.stringify({ keys, all_colors: allColors }),
    }),
  removeMembers: (key: string, keys: string[], allColors: boolean) =>
    request<MembershipResult>(`${yours(key)}/members/remove`, {
      method: "POST",
      body: JSON.stringify({ keys, all_colors: allColors }),
    }),
  restoreMembers: (key: string, reversals: Record<string, MembershipReversal>) =>
    request<RestoreOutcome>(`${yours(key)}/members/restore`, { method: "POST", body: JSON.stringify({ reversals }) }),
  setThemeIcon: (key: string, icon: string | null) =>
    request<CustomThemeItem>(`${yours(key)}/icon`, { method: "PUT", body: JSON.stringify({ icon }) }),
  palettes: (selection: number) => request<PaletteCard[]>(`${base(selection)}/palettes`),
  createPalette: (start: string) =>
    request<PaletteItem>("/api/palettes", { method: "POST", body: JSON.stringify({ start }) }),
  copyPalette: (key: string) =>
    request<PaletteItem>("/api/palettes/copy", { method: "POST", body: JSON.stringify({ key }) }),
  adoptPalette: (key: string) =>
    request<PaletteItem>("/api/palettes/adopt", { method: "POST", body: JSON.stringify({ key }) }),
  previewPalette: (key: string, recipe: PaletteRecipe) =>
    request<WaterPalettes>(`${palette(key)}/preview`, { method: "POST", body: JSON.stringify({ recipe }) }),
  baseColor: (key: string, recipe: PaletteRecipe, target: number | WaterSet, color: Color) =>
    request<Adjustment>(`${palette(key)}/base-color`, {
      method: "POST",
      body: JSON.stringify({ recipe, target, color }),
    }),
  renamePalette: (key: string, name: string) =>
    request<PaletteItem>(palette(key), { method: "PATCH", body: JSON.stringify({ name }) }),
  savePaletteRecipe: (key: string, recipe: PaletteRecipe) =>
    request<PaletteItem>(`${palette(key)}/recipe`, { method: "PUT", body: JSON.stringify(recipe) }),
  deletePalette: (key: string) => request<void>(palette(key), { method: "DELETE" }),
  standardPalette: () => request<Color[]>("/api/palettes/standard"),
  rideColors: () => request<RideColorTable>("/api/palettes/ride-colors"),
  samples: () => request<SampleSprite[]>("/api/palettes/samples"),
  sample: (key: string) => request<SampleSprite>(`/api/palettes/samples/${encodeKey(key)}`),
};
