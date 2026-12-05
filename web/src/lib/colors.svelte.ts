import { api } from "./api";
import { app } from "./app.svelte";
import { colorsText } from "./messages";
import { editor } from "./palette-editor.svelte";
import { recall, remember } from "./storage";
import type { Decision, PaletteCard, PaletteItem, PaletteSource, Reversal, State } from "./types";

export type PaletteFilter = "all" | PaletteSource;

/** The palette a new one starts from when the park keeps none: the game's own water. */
const NATURAL_WATER = "rct2.water.wtrcyan";
const STATES: Record<Decision, State> = { keep: "keep", reject: "reject", undecided: "undecided" };

/** The decision a click leaves: the chosen one, or none when it was chosen already. */
function toggled(current: Decision | null, chosen: Decision): Decision | null {
  return current === chosen ? null : chosen;
}

function decided(card: PaletteCard, decision: Decision | null): PaletteCard {
  return { ...card, own: decision, state: decision === null ? "undecided" : STATES[decision], origin: decision === null ? "none" : "own" };
}

function message(name: string, decision: Decision | null, replaced: string[]): string {
  if (decision === "keep") return replaced.length === 0 ? colorsText.usesNow(name) : colorsText.switched(name, replaced);
  if (decision === "reject") return colorsText.rejectedPalette(name);
  if (decision === "undecided") return colorsText.laterPalette(name);
  return colorsText.clearedPalette(name);
}

/**
 * The palettes the Colors tab lists for the open selection, and the one open in its panel.
 *
 * Keeping a palette switches the park to it: the server sets every other kept palette undecided and returns their
 * previous decisions, so one undo puts the old palette back.
 */
class ColorsState {
  cards = $state<PaletteCard[]>([]);
  openKey = $state<string | null>(recall("open-palette", { key: null as string | null }).key);
  filter = $state<PaletteFilter>(recall("colors-filter", { filter: "all" as PaletteFilter }).filter);
  loaded = $state(false);
  kept = $derived(this.cards.filter((card) => card.state === "keep"));
  open = $derived(this.cards.find((card) => card.key === this.openKey) ?? null);

  async load(selection: number): Promise<void> {
    const cards = await api.palettes(selection);
    this.cards = cards;
    this.loaded = true;
    if (this.openKey !== null && !cards.some((card) => card.key === this.openKey)) this.choose(null);
    editor.sync(cards);
  }

  choose(key: string | null): void {
    this.openKey = key;
    remember("open-palette", { key });
  }

  setFilter(filter: PaletteFilter): void {
    this.filter = filter;
    remember("colors-filter", { filter });
  }

  private patch(changed: PaletteCard[]): void {
    this.cards = this.cards.map((card) => changed.find((item) => item.key === card.key) ?? card);
  }

  /** Shows the decision at once, then saves it with an undo that also restores the palette it replaced. */
  async decide(selection: number, card: PaletteCard, chosen: Decision): Promise<void> {
    const next = toggled(card.own, chosen);
    const before = this.cards;
    const switched = next === "keep" ? this.kept.filter((item) => item.key !== card.key) : [];
    this.patch([decided(card, next), ...switched.map((item) => decided(item, null))]);
    const saved = await app.save(async () => {
      const result = await api.decideObject(selection, card.key, next, false);
      const others = Object.keys(result.previous).filter((key) => key !== card.key);
      const replaced = others
        .filter((key) => result.previous[key] === "keep")
        .map((key) => before.find((item) => item.key === key)?.name ?? key);
      const reversals: Record<string, Reversal> = Object.fromEntries(
        Object.entries(result.previous).map(([key, restore]) => [key, { restore, expected: key === card.key ? next : null }]),
      );
      app.notify(message(card.name, next, replaced), () => api.restoreObjects(selection, reversals));
    });
    if (!saved) this.cards = before;
    app.changed();
  }

  /** The palette "New palette" starts from: the one in the park, or the game's own water. */
  startKey(): string | null {
    const start =
      this.kept[0] ??
      this.cards.find((card) => card.key.endsWith(NATURAL_WATER)) ??
      this.cards.find((card) => card.source === "built_in") ??
      this.cards[0];
    return start?.key ?? null;
  }

  /** Runs a change that makes a palette of yours, then opens it in the editor. */
  private async made(action: () => Promise<PaletteItem>): Promise<void> {
    await app.save(async () => {
      const item = await action();
      app.revive([item.key]);
      this.choose(item.key);
      editor.open(item);
    });
    app.changed();
  }

  async create(): Promise<void> {
    const start = this.startKey();
    if (start !== null) await this.made(() => api.createPalette(start));
  }

  async copy(key: string): Promise<void> {
    await this.made(() => api.copyPalette(key));
  }

  async adopt(key: string): Promise<void> {
    let name = "";
    await app.save(async () => {
      const item = await api.adoptPalette(key);
      app.revive([item.key]);
      this.choose(item.key);
      name = item.name;
    });
    if (name !== "") app.notify(colorsText.adopted(name), null);
    app.changed();
  }

  async remove(key: string): Promise<void> {
    const name = this.cards.find((card) => card.key === key)?.name ?? "";
    await app.save(async () => {
      await api.deletePalette(key);
      app.forget([key]);
      this.cards = this.cards.filter((card) => card.key !== key);
      if (this.openKey === key) this.choose(null);
      if (editor.key === key) editor.close();
      app.notify(colorsText.deleted(name), null);
    });
    app.changed();
  }
}

export const colors = new ColorsState();
