import { api, ApiError } from "./api";
import { CLIENT_ID } from "./client";
import { LiveConnection } from "./live.svelte";
import { text } from "./messages";
import { options } from "./options.svelte";
import { recall, remember } from "./storage";
import type { ChangeMessage, ExportResult, Listing, RemovalResult, RemovalScope, RestoreOutcome, Selection, Summary } from "./types";

export type View = "themes" | "objects" | "rides" | "colors";

const VIEWS: View[] = ["themes", "objects", "rides", "colors"];
export const RIDE_LISTINGS: Listing[] = ["ride", "shop"];
/** Listings the Colors view shows in place of the object views: every water object is a palette. */
export const COLOR_LISTINGS: Listing[] = ["water"];

/** An object to open in the object panel, asked for from another view. */
export interface Reveal {
  key: string;
  listing: Listing;
}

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

/** A removal waiting for the person to confirm it, with what it would take out of the library. */
export interface PendingRemoval {
  keys: string[];
  scope: RemovalScope;
  plan: RemovalResult;
}

/** A theme of yours waiting for the person to confirm deleting it. */
export interface PendingThemeDeletion {
  key: string;
  name: string;
}

/** A palette of yours waiting for the person to confirm deleting it. */
export interface PendingPaletteDeletion {
  key: string;
  name: string;
}

interface SaveFailure {
  message: string;
  retry: () => Promise<void>;
}

const REFRESH_DELAY = 400;
const TOAST_DURATION = 6000;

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
  exported = $state<ExportResult | null>(null);
  selectionsOpen = $state(false);
  optionsOpen = $state(false);
  aboutOpen = $state(false);
  helpOpen = $state(false);
  pending = $state(0);
  lastSaved = $state<Date | null>(null);
  failure = $state<SaveFailure | null>(null);
  toast = $state<Toast | null>(null);
  note = $state<StatusNote | null>(null);
  private lastUndo: Undo | null = null;
  /** Views opened so far; each stays in place while hidden, so coming back finds it as it was left. */
  visited = $state<View[]>([this.view]);
  revealed = $state<Reveal | null>(null);
  removal = $state<PendingRemoval | null>(null);
  themeDeletion = $state<PendingThemeDeletion | null>(null);
  paletteDeletion = $state<PendingPaletteDeletion | null>(null);
  /** Objects taken out of the library and themes deleted since the page opened; panels showing one close. */
  removed = $state<ReadonlySet<string>>(new Set());
  readonly live = new LiveConnection({
    onChange: (change) => this.heard(change),
    onMissed: () => void this.catchUp(),
  });
  private refreshTimer: ReturnType<typeof setTimeout> | undefined;
  private toastTimer: ReturnType<typeof setTimeout> | undefined;

  /** While a dialog is open, keyboard shortcuts belong to it. */
  get dialogOpen(): boolean {
    return (
      this.exportOpen ||
      this.selectionsOpen ||
      this.optionsOpen ||
      this.aboutOpen ||
      this.helpOpen ||
      this.removal !== null ||
      this.themeDeletion !== null ||
      this.paletteDeletion !== null
    );
  }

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
    if (!this.visited.includes(view)) this.visited = [...this.visited, view];
    remember("view", { name: view });
    history.replaceState(null, "", `#${view}`);
  }

  /** Switches to the view listing ``key``; that view picks up ``revealed`` and opens the object in its panel. */
  reveal(key: string, listing: Listing): void {
    this.revealed = { key, listing };
    if (COLOR_LISTINGS.includes(listing)) this.show("colors");
    else this.show(RIDE_LISTINGS.includes(listing) ? "rides" : "objects");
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
    if (change.kind === "custom_themes" || change.kind === "custom_palettes") {
      if (options.current.othersChanges) this.tell(text.othersChanged);
      this.changed();
      return;
    }
    if (change.kind === "library") {
      this.forget(change.keys);
      if (options.current.othersChanges) this.tell(text.othersRemoved(change.keys.length));
      this.changed();
      return;
    }
    if (change.kind === "export_settings" || change.selection !== this.selection) return;
    if (options.current.othersChanges) this.tell(text.othersChanged);
    this.changed();
  }

  /** Reloads everything after changes went by unheard. */
  async catchUp(): Promise<void> {
    await this.guard(() => this.syncSelections());
    this.changed();
  }

  /** Asks what a removal would take out of the library, then opens the confirmation for it. */
  async requestRemoval(keys: string[], scope: RemovalScope): Promise<void> {
    await this.guard(async () => {
      this.removal = { keys, scope, plan: await api.removeFromLibrary(keys, scope, true) };
    });
  }

  /** Carries out the removal waiting for confirmation; a failure stays in the dialog for the person to read. */
  async confirmRemoval(): Promise<void> {
    const pending = this.removal;
    if (pending === null) return;
    const result = await api.removeFromLibrary(pending.keys, pending.scope, false);
    this.removal = null;
    this.forget(result.objects.map((item) => item.key));
    this.showToast({ message: text.removedNotice(result.objects.length), undo: null });
    this.changed();
  }

  forget(keys: string[]): void {
    this.removed = new Set([...this.removed, ...keys]);
  }

  /** Lets panels show keys again that came back, as a deleted theme of yours does when it is adopted. */
  revive(keys: string[]): void {
    this.removed = new Set([...this.removed].filter((key) => !keys.includes(key)));
  }

  /** Opens the question whether to delete a palette of yours. */
  askPaletteDeletion(key: string, name: string): void {
    this.paletteDeletion = { key, name };
  }

  /** Opens the question whether to delete a theme of yours. */
  askThemeDeletion(key: string, name: string): void {
    this.themeDeletion = { key, name };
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

  /** Shows a short notice; a change that can be undone becomes the one Z undoes, notice or not. */
  notify(message: string, undo: Undo | null): void {
    this.lastUndo = undo;
    if (undo !== null && !options.current.undoNotices) return;
    this.showToast({ message, undo });
  }

  async undoLast(): Promise<void> {
    const undo = this.lastUndo;
    this.lastUndo = null;
    this.toast = null;
    if (undo === null) return;
    const saved = await this.save(async () => this.undone(await undo()));
    if (saved) this.changed();
  }

  private undone(outcome: RestoreOutcome): void {
    if (outcome.skipped.length > 0) this.tell(text.undoSkipped(outcome.skipped.length));
    if (outcome.restored.length > 0 && options.current.undoNotices) this.showToast({ message: text.undone, undo: null });
  }

  private showToast(toast: Toast): void {
    clearTimeout(this.toastTimer);
    this.toast = toast;
    this.toastTimer = setTimeout(() => (this.toast = null), TOAST_DURATION);
  }

  /** Runs ``action``, telling the person about failures they can understand; the editor's own slips go to the console. */
  async guard(action: () => Promise<void>): Promise<void> {
    try {
      await action();
    } catch (error) {
      if (error instanceof ApiError && !error.explained) {
        console.warn(error);
        return;
      }
      this.error = describe(error);
    }
  }
}

export const app = new AppState();
