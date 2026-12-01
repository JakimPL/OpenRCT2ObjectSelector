import { api } from "./api";
import { app } from "./app.svelte";
import { text } from "./messages";
import { options } from "./options.svelte";
import { recall, remember } from "./storage";
import type { CustomThemeItem, MembershipReversal, ThemeDecision, ThemeDetail } from "./types";
import { themeMessage } from "../components/objects/decisions";

/** An object to add to or remove from a theme, as a card or the object panel shows it. */
export interface Pick {
  key: string;
  name: string;
  /** Whether the pick stands for its whole color set, as a card does with one card per color set. */
  allColors: boolean;
}

/** What the tray keeps across reloads and restarts; the themes themselves are saved on the server. */
interface TrayMemory {
  /** The theme open in the tray, or ``null`` while the tray is closed. */
  open: string | null;
  /** The theme built last, which Ctrl+click opens again. */
  last: string | null;
  expanded: boolean;
}

const STORAGE_NAME = "theme-tray";
const DEFAULT_MEMORY: TrayMemory = { open: null, last: null, expanded: true };

/** How to undo a membership change: put each object back while it is still where this page left it. */
function membershipReversals(previous: Record<string, boolean>, saved: boolean): Record<string, MembershipReversal> {
  return Object.fromEntries(Object.entries(previous).map(([key, restore]) => [key, { restore, expected: saved }]));
}

function subject(picks: Pick[]): string {
  const first = picks[0];
  return picks.length === 1 && first !== undefined ? `“${first.name}”` : text.objectCount(picks.length);
}

/** The first "New theme" name nobody uses yet, ignoring case as the server does. */
function freeName(themes: CustomThemeItem[]): string {
  const taken = new Set(themes.map((theme) => theme.name.toLowerCase()));
  let number = 1;
  while (taken.has(text.newThemeName(number).toLowerCase())) number += 1;
  return text.newThemeName(number);
}

/**
 * The theme of yours being built on the Objects view, shown in a tray under the grid.
 *
 * Every change saves at once on the server. Which theme is open, and whether the tray is expanded, is remembered in
 * this browser, so a reload or a restart brings the tray back as it was.
 */
class ThemeTray {
  openKey = $state<string | null>(null);
  lastKey = $state<string | null>(null);
  expanded = $state(true);
  /** Every theme of yours, as last loaded from the server. */
  themes = $state<CustomThemeItem[]>([]);
  /** The open theme as the current selection sees it, with a card for each member. */
  detail = $state<ThemeDetail | null>(null);
  /** Whether the open theme's name is waiting to be typed, as it is right after the theme starts. */
  naming = $state(false);
  theme = $derived(this.themes.find((item) => item.key === this.openKey) ?? null);
  members = $derived(new Set(this.theme?.members ?? []));

  constructor() {
    const memory = recall(STORAGE_NAME, DEFAULT_MEMORY);
    this.openKey = memory.open;
    this.lastKey = memory.last;
    this.expanded = memory.expanded;
  }

  private store(): void {
    remember(STORAGE_NAME, { open: this.openKey, last: this.lastKey, expanded: this.expanded });
  }

  /** Reads the themes of yours, and the open one as ``selection`` sees it; a theme deleted elsewhere closes. */
  async load(selection: number): Promise<void> {
    const themes = await api.customThemes();
    this.themes = themes;
    const known = (key: string | null): boolean => key !== null && themes.some((item) => item.key === key);
    if (!known(this.openKey)) this.openKey = null;
    if (!known(this.lastKey)) this.lastKey = null;
    this.store();
    this.detail = this.openKey === null ? null : await api.theme(selection, this.openKey);
  }

  open(key: string): void {
    this.openKey = key;
    this.lastKey = key;
    this.store();
  }

  close(): void {
    const name = this.theme?.name;
    this.openKey = null;
    this.naming = false;
    this.detail = null;
    this.store();
    if (name !== undefined) app.tell(text.themeSaved(name));
  }

  toggleExpanded(): void {
    this.expanded = !this.expanded;
    this.store();
  }

  private replace(theme: CustomThemeItem): void {
    this.themes = this.themes.map((item) => (item.key === theme.key ? theme : item));
  }

  /** The theme a pick goes to: the open one, or the one built last. */
  private target(): string | null {
    return this.openKey ?? (this.themes.some((item) => item.key === this.lastKey) ? this.lastKey : null);
  }

  /** Adds an object, or removes it when it is already a member; starts a theme when there is none to go to. */
  async pick(selection: number, pick: Pick): Promise<void> {
    const key = this.target();
    if (key === null) {
      await this.start(selection, [pick]);
      return;
    }
    this.open(key);
    await this.change(selection, key, [pick], !this.members.has(pick.key));
  }

  /** Adds every object of a run that isn't a member yet. */
  async addRun(selection: number, picks: Pick[]): Promise<void> {
    const fresh = picks.filter((pick) => !this.members.has(pick.key));
    if (fresh.length === 0) return;
    const key = this.target();
    if (key === null) {
      await this.start(selection, fresh);
      return;
    }
    this.open(key);
    await this.change(selection, key, fresh, true);
  }

  private async change(selection: number, key: string, picks: Pick[], adding: boolean): Promise<void> {
    const theme = this.theme;
    if (theme === null) return;
    const keys = picks.map((pick) => pick.key);
    this.replace({
      ...theme,
      members: adding ? [...theme.members, ...keys] : theme.members.filter((member) => !keys.includes(member)),
    });
    const allColors = picks.some((pick) => pick.allColors);
    const saved = await app.save(async () => {
      const result = adding ? await api.addMembers(key, keys, allColors) : await api.removeMembers(key, keys, allColors);
      this.replace(result.theme);
      const message = adding
        ? picks.length === 1 ? text.addedTo(subject(picks), theme.name) : text.addedRun(picks.length, theme.name)
        : text.removedFrom(subject(picks), theme.name);
      app.notify(message, () => api.restoreMembers(key, membershipReversals(result.previous, adding)));
    });
    if (!saved) this.replace(theme);
    app.changed();
    void app.guard(() => this.load(selection));
  }

  /** Starts a theme with the given objects and opens it with its name ready to type. */
  async start(selection: number, picks: Pick[]): Promise<void> {
    await app.save(async () => {
      const existing = await api.customThemes();
      const created = await api.createCustomTheme(freeName(existing));
      if (options.current.newThemes === "keep") await api.decideTheme(selection, created.key, "keep");
      const theme = picks.length === 0 ? created : (await api.addMembers(created.key, picks.map((pick) => pick.key), picks.some((pick) => pick.allColors))).theme;
      this.themes = [...existing, theme];
      this.open(created.key);
      this.naming = true;
      this.expanded = true;
      this.store();
      if (picks.length > 0) app.notify(text.startedTheme(theme.name, subject(picks)), null);
    });
    app.changed();
    await app.guard(() => this.load(selection));
  }

  async rename(selection: number, key: string, name: string): Promise<void> {
    this.naming = false;
    await app.save(async () => this.replace(await api.renameCustomTheme(key, name)));
    app.changed();
    await app.guard(() => this.load(selection));
  }

  async remove(key: string): Promise<void> {
    const name = this.themes.find((item) => item.key === key)?.name ?? "";
    await app.save(async () => {
      await api.deleteCustomTheme(key);
      app.forget([key]);
      this.themes = this.themes.filter((item) => item.key !== key);
      if (this.openKey === key) this.openKey = null;
      if (this.lastKey === key) this.lastKey = null;
      this.store();
      app.notify(text.themeDeleted(name), null);
    });
    app.changed();
  }

  /** Takes over a theme exported by Object Selector elsewhere; returns its key as a theme of yours. */
  async adopt(selection: number, key: string, name: string): Promise<string | null> {
    let adopted: string | null = null;
    await app.save(async () => {
      adopted = (await api.adoptCustomTheme(key)).key;
      app.notify(text.adopted(name), null);
    });
    app.changed();
    await app.guard(() => this.load(selection));
    return adopted;
  }

  async setIcon(selection: number, key: string, icon: string, name: string): Promise<void> {
    await app.save(async () => {
      this.replace(await api.setThemeIcon(key, icon));
      app.notify(text.iconChosen(name), null);
    });
    app.changed();
    await app.guard(() => this.load(selection));
  }

  /** Keeps or rejects the open theme in ``selection``; choosing the current decision clears it. */
  async decide(selection: number, decision: ThemeDecision): Promise<void> {
    const detail = this.detail;
    if (detail === null) return;
    const theme = detail.theme;
    const next = theme.decision === decision ? null : decision;
    this.detail = { ...detail, theme: { ...theme, decision: next } };
    await app.save(async () => {
      const result = await api.decideTheme(selection, theme.key, next);
      app.notify(themeMessage(theme.name, next), () =>
        api.restoreTheme(selection, theme.key, { restore: result.previous, expected: next }),
      );
    });
    app.changed();
  }
}

export const tray = new ThemeTray();
