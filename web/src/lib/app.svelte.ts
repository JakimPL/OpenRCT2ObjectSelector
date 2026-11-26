import { api, ApiError } from "./api";
import { CLIENT_ID } from "./client";
import { LiveConnection } from "./live.svelte";
import { text } from "./messages";
import type { ChangeMessage, RestoreOutcome, Selection, Summary } from "./types";

export type View = "themes" | "objects" | "rides";

const VIEWS: View[] = ["themes", "objects", "rides"];

/** The view named in the address, so a reload or a shared link opens the same tab. */
function viewInAddress(): View | null {
  return VIEWS.find((view) => location.hash === `#${view}`) ?? null;
}

/** Puts back what a change replaced, as far as nobody has changed it again since. */
export type Undo = () => Promise<RestoreOutcome>;

export interface Toast {
  message: string;
  undo: Undo | null;
}

/** A quiet line in the status bar; a newer note replaces the older one. */
export interface StatusNote {
  message: string;
  at: Date;
}

interface SaveFailure {
  message: string;
  retry: () => Promise<void>;
}

const REFRESH_DELAY = 400;
const TOAST_DURATION = 6000;
const STORAGE_PREFIX = "objectselector.";

/** Reads a remembered value; browsers that block storage simply start from the default. */
export function recall<Value extends object>(name: string, fallback: Value): Value {
  try {
    const stored = localStorage.getItem(STORAGE_PREFIX + name);
    return stored === null ? fallback : { ...fallback, ...(JSON.parse(stored) as Value) };
  } catch {
    return fallback;
  }
}

export function remember(name: string, value: unknown): void {
  try {
    localStorage.setItem(STORAGE_PREFIX + name, JSON.stringify(value));
  } catch {
    // Storage can be full or disabled; the editor then forgets the view on reload.
  }
}

function describe(error: unknown): string {
  return error instanceof ApiError || error instanceof Error ? error.message : text.errorPrefix;
}

class AppState {
  selections = $state<Selection[]>([]);
  selection = $state<number | null>(null);
  view = $state<View>(viewInAddress() ?? recall("view", { name: "themes" as View }).name);
  summary = $state<Summary | null>(null);
  error = $state<string | null>(null);
  revision = $state(0);
  exportOpen = $state(false);
  selectionsOpen = $state(false);
  pending = $state(0);
  lastSaved = $state<Date | null>(null);
  failure = $state<SaveFailure | null>(null);
  toast = $state<Toast | null>(null);
  note = $state<StatusNote | null>(null);
  readonly live = new LiveConnection({
    onChange: (change) => this.heard(change),
    onMissed: () => void this.catchUp(),
  });
  private refreshTimer: ReturnType<typeof setTimeout> | undefined;
  private toastTimer: ReturnType<typeof setTimeout> | undefined;

  async start(): Promise<void> {
    this.live.start();
    await this.guard(async () => {
      this.selections = await api.selections();
      const remembered = recall("selection", { identifier: -1 }).identifier;
      const known = this.selections.some((item) => item.identifier === remembered);
      this.selection = known ? remembered : (this.selections[0]?.identifier ?? null);
      await this.refreshSummary();
    });
  }

  async refreshSummary(): Promise<void> {
    if (this.selection === null) return;
    this.summary = await api.summary(this.selection);
  }

  show(view: View): void {
    this.view = view;
    remember("view", { name: view });
    history.replaceState(null, "", `#${view}`);
  }

  /** Asks lists and counts to catch up with saved changes, once per burst of quick decisions. */
  changed(): void {
    clearTimeout(this.refreshTimer);
    this.refreshTimer = setTimeout(() => {
      this.revision += 1;
      void this.guard(() => this.refreshSummary());
    }, REFRESH_DELAY);
  }

  async choose(selection: number): Promise<void> {
    this.selection = selection;
    remember("selection", { identifier: selection });
    this.revision += 1;
    await this.guard(() => this.refreshSummary());
  }

  async reloadSelections(): Promise<void> {
    this.selections = await api.selections();
  }

  /** Reloads the list of selections and moves away from the open one if someone deleted it. */
  async syncSelections(): Promise<void> {
    await this.reloadSelections();
    const first = this.selections[0];
    if (this.selection === null || first === undefined) return;
    if (this.selections.some((item) => item.identifier === this.selection)) return;
    this.tell(text.selectionRemoved);
    await this.choose(first.identifier);
  }

  /** Brings what someone else saved onto this page; this page's own changes already show. */
  heard(change: ChangeMessage): void {
    if (change.origin === CLIENT_ID) return;
    if (change.kind === "selections") {
      void this.guard(() => this.syncSelections());
      return;
    }
    if (change.selection !== this.selection) return;
    this.tell(text.othersChanged);
    this.changed();
  }

  /** Reloads everything after changes went by unheard. */
  async catchUp(): Promise<void> {
    await this.guard(() => this.syncSelections());
    this.changed();
  }

  tell(message: string): void {
    this.note = { message, at: new Date() };
  }

  async createSelection(name: string): Promise<void> {
    await this.guard(async () => {
      const created = await api.createSelection(name);
      await this.reloadSelections();
      await this.choose(created.identifier);
    });
  }

  async renameSelection(name: string): Promise<void> {
    const selection = this.selection;
    if (selection === null) return;
    await this.guard(async () => {
      await api.renameSelection(selection, name);
      await this.reloadSelections();
    });
  }

  /** Runs a change that writes to the server, tracking it for the save indicator; a failure can be retried. */
  async save(action: () => Promise<void>): Promise<boolean> {
    this.pending += 1;
    try {
      await action();
      this.lastSaved = new Date();
      this.failure = null;
      return true;
    } catch (error) {
      this.failure = { message: describe(error), retry: async () => void (await this.save(action)) };
      return false;
    } finally {
      this.pending -= 1;
    }
  }

  notify(message: string, undo: Undo | null): void {
    clearTimeout(this.toastTimer);
    this.toast = { message, undo };
    this.toastTimer = setTimeout(() => (this.toast = null), TOAST_DURATION);
  }

  async undoLast(): Promise<void> {
    const undo = this.toast?.undo;
    this.toast = null;
    if (!undo) return;
    const saved = await this.save(async () => this.undone(await undo()));
    if (saved) this.changed();
  }

  private undone(outcome: RestoreOutcome): void {
    if (outcome.skipped.length > 0) this.tell(text.undoSkipped(outcome.skipped.length));
    if (outcome.restored.length > 0) this.notify(text.undone, null);
  }

  async guard(action: () => Promise<void>): Promise<void> {
    try {
      this.error = null;
      await action();
    } catch (error) {
      this.error = describe(error);
    }
  }
}

export const app = new AppState();
