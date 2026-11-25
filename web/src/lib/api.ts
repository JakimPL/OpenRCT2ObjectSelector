import type {
  CombineResult,
  Decision,
  ExportResult,
  ImportResult,
  MissingMembers,
  ObjectCard,
  ObjectDecisionResult,
  ObjectDetail,
  ObjectQuery,
  Operation,
  Page,
  ParkItem,
  RideFacets,
  Selection,
  Summary,
  ThemeCard,
  ThemeDecision,
  ThemeDecisionResult,
  ThemeDetail,
  ThemeQuery,
} from "./types";

export class ApiError extends Error {}

type QueryValue = string | number | boolean | null;

function queryString(parameters: Record<string, QueryValue>): string {
  const search = new URLSearchParams();
  for (const [name, value] of Object.entries(parameters)) {
    if (value !== null && value !== "") search.set(name, String(value));
  }
  return search.toString();
}

async function request<Result>(path: string, init: RequestInit = {}): Promise<Result> {
  const response = await fetch(path, {
    ...init,
    headers: init.body ? { "Content-Type": "application/json" } : undefined,
  });
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const message =
      body !== null && typeof body === "object" && "message" in body ? String(body.message) : response.statusText;
    throw new ApiError(message);
  }
  if (response.status === 204) return undefined as Result;
  return (await response.json()) as Result;
}

const encodeKey = (key: string): string => encodeURIComponent(key);
const base = (selection: number): string => `/api/selections/${selection}`;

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
  importSelection: (name: string, park: string, missingMembers: MissingMembers) =>
    request<ImportResult>("/api/selections/import", {
      method: "POST",
      body: JSON.stringify({ name, park, missing_members: missingMembers }),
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
  restoreObjects: (selection: number, decisions: Record<string, Decision | null>) =>
    request<{ previous: Record<string, Decision | null> }>(`${base(selection)}/objects/decisions`, {
      method: "PUT",
      body: JSON.stringify({ decisions }),
    }),
  decideTheme: (selection: number, key: string, decision: ThemeDecision | null) =>
    request<ThemeDecisionResult>(`${base(selection)}/themes/${encodeKey(key)}/decision`, {
      method: "PUT",
      body: JSON.stringify({ decision }),
    }),
  templates: () => request<string[]>("/api/templates"),
  rideFacets: () => request<RideFacets>("/api/rides"),
  exportPark: (selection: number, name: string, template: string, overwrite: boolean) =>
    request<ExportResult>(`${base(selection)}/export`, {
      method: "POST",
      body: JSON.stringify({ name, template, overwrite }),
    }),
};
