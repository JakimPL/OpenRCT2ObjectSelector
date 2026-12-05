import { api } from "./api";
import { app } from "./app.svelte";
import { NEUTRAL, layerOf, withLayer, type EditItem } from "./palette/model";
import { recall, remember } from "./storage";
import type { Adjustment, Color, PaletteCard, PaletteItem, PaletteRecipe, WaterPalettes, WaterSet } from "./types";

export type PreviewTab = "scene" | "ride";

/** What the editor keeps across reloads; the palette itself is saved on the server. */
interface EditorMemory {
  key: string | null;
  item: EditItem;
  waterSet: WaterSet;
  tab: PreviewTab;
}

/** What a palette of yours brings into the editor, as a palette card or a change on the server returns it. */
type Editable = Pick<PaletteItem, "key" | "name" | "palettes"> & { yours: PaletteItem["yours"] | null };

const STORAGE_NAME = "palette-editor";
const DEFAULT_MEMORY: EditorMemory = { key: null, item: "whole", waterSet: "waves", tab: "scene" };
const HISTORY_LIMIT = 100;

const same = (first: PaletteRecipe | null, second: PaletteRecipe | null): boolean =>
  JSON.stringify(first) === JSON.stringify(second);

/**
 * The palette of yours open in the editor, with its own undo history.
 *
 * Moving a control tries the recipe: the server works out the colors, one request at a time with the newest recipe
 * winning, and nothing is saved. Letting go commits it: the recipe joins the history and is saved. Compare shows the
 * start palette in every preview while it is held.
 */
class PaletteEditor {
  key = $state<string | null>(null);
  item = $state<EditItem>("whole");
  waterSet = $state<WaterSet>("waves");
  tab = $state<PreviewTab>("scene");
  compare = $state(false);
  name = $state("");
  startName = $state("");
  start = $state<WaterPalettes | null>(null);
  recipe = $state<PaletteRecipe | null>(null);
  palettes = $state<WaterPalettes | null>(null);
  undoStack = $state<PaletteRecipe[]>([]);
  redoStack = $state<PaletteRecipe[]>([]);
  /** The palettes every preview paints with: the start palette while Compare is held. */
  shown = $derived(this.compare ? this.start : this.palettes);
  /** The key remembered from the last visit, opened again once the palettes have loaded. */
  private remembered: string | null;
  private committed: PaletteRecipe | null = null;
  private saved: PaletteRecipe | null = null;
  private previewing = false;
  private queued: PaletteRecipe | null = null;
  private saving: Promise<void> = Promise.resolve();

  constructor() {
    const memory = recall(STORAGE_NAME, DEFAULT_MEMORY);
    this.remembered = memory.key;
    this.item = memory.item;
    this.waterSet = memory.waterSet;
    this.tab = memory.tab;
  }

  store(): void {
    remember(STORAGE_NAME, { key: this.key, item: this.item, waterSet: this.waterSet, tab: this.tab });
  }

  /** The ramp or water set that base color and the sliders below it work on, or ``null`` for the whole palette. */
  get target(): number | WaterSet | null {
    if (typeof this.item === "number") return this.item;
    return this.item === "water" ? this.waterSet : null;
  }

  open(palette: Editable): void {
    const yours = palette.yours;
    if (yours === null) return;
    if (palette.key !== this.key && palette.key !== this.remembered) this.item = "whole";
    this.remembered = null;
    this.key = palette.key;
    this.name = palette.name;
    this.startName = yours.start_name;
    this.start = yours.start;
    this.recipe = yours.recipe;
    this.committed = yours.recipe;
    this.saved = yours.recipe;
    this.palettes = palette.palettes;
    this.undoStack = [];
    this.redoStack = [];
    this.compare = false;
    this.store();
  }

  close(): void {
    this.key = null;
    this.remembered = null;
    this.compare = false;
    this.store();
  }

  /** Follows the palettes as the server lists them: reopens the remembered one, and takes in others' changes. */
  sync(cards: PaletteCard[]): void {
    const wanted = this.key ?? this.remembered;
    if (wanted === null) return;
    const card = cards.find((item) => item.key === wanted);
    if (card?.yours == null) {
      if (this.key !== null) this.close();
      this.remembered = null;
      return;
    }
    if (this.key === null) {
      this.open(card);
      return;
    }
    const settled = !this.previewing && same(this.committed, this.saved) && same(this.recipe, this.committed);
    if (settled && !same(card.yours.recipe, this.saved)) this.open(card);
    else if (settled) this.name = card.name;
  }

  choose(item: EditItem): void {
    this.item = item;
    this.store();
  }

  chooseWaterSet(waterSet: WaterSet): void {
    this.waterSet = waterSet;
    this.store();
  }

  chooseTab(tab: PreviewTab): void {
    this.tab = tab;
    this.store();
  }

  /** Shows a recipe while a control moves, saving nothing. */
  try(recipe: PaletteRecipe): void {
    this.recipe = recipe;
    this.preview(recipe);
  }

  /** Makes a recipe the palette's own: it joins the history and is saved. */
  commit(recipe: PaletteRecipe): void {
    const before = this.committed;
    if (before === null || same(before, recipe)) {
      this.try(recipe);
      return;
    }
    this.undoStack = [...this.undoStack, before].slice(-HISTORY_LIMIT);
    this.redoStack = [];
    this.settle(recipe);
  }

  /** Changes the recipe at once, by try while ``live`` and by commit otherwise. */
  change(recipe: PaletteRecipe, live: boolean): void {
    if (live) this.try(recipe);
    else this.commit(recipe);
  }

  undo(): void {
    const previous = this.undoStack.at(-1);
    if (previous === undefined || this.committed === null) return;
    this.undoStack = this.undoStack.slice(0, -1);
    this.redoStack = [...this.redoStack, this.committed];
    this.settle(previous);
  }

  redo(): void {
    const next = this.redoStack.at(-1);
    if (next === undefined || this.committed === null) return;
    this.redoStack = this.redoStack.slice(0, -1);
    this.undoStack = [...this.undoStack, this.committed];
    this.settle(next);
  }

  private settle(recipe: PaletteRecipe): void {
    this.committed = recipe;
    this.try(recipe);
    this.save(recipe);
  }

  /** Asks the server for the colors of ``recipe``; while one request runs, only the newest recipe waits. */
  private preview(recipe: PaletteRecipe): void {
    if (this.previewing) {
      this.queued = recipe;
      return;
    }
    const key = this.key;
    if (key === null) return;
    this.previewing = true;
    void app
      .guard(async () => {
        const palettes = await api.previewPalette(key, recipe);
        if (this.key === key) this.palettes = palettes;
      })
      .finally(() => {
        this.previewing = false;
        const next = this.queued;
        this.queued = null;
        if (next !== null && this.key === key) this.preview(next);
      });
  }

  /** Saves recipes in the order they were committed. */
  private save(recipe: PaletteRecipe): void {
    const key = this.key;
    if (key === null) return;
    this.saving = this.saving.then(async () => {
      const saved = await app.save(async () => {
        await api.savePaletteRecipe(key, recipe);
        if (this.key === key) this.saved = recipe;
      });
      if (saved) app.changed();
    });
  }

  async rename(name: string): Promise<void> {
    const key = this.key;
    const trimmed = name.trim();
    if (key === null || trimmed === "" || trimmed === this.name) return;
    await app.save(async () => {
      const item = await api.renamePalette(key, trimmed);
      if (this.key === key) this.name = item.name;
    });
    app.changed();
  }

  setWhole(adjustment: Adjustment, live: boolean): void {
    if (this.recipe !== null) this.change({ ...this.recipe, whole: adjustment }, live);
  }

  setAdjustment(target: number | WaterSet, adjustment: Adjustment, live: boolean): void {
    if (this.recipe === null) return;
    const layer = layerOf(this.recipe, target);
    this.change(withLayer(this.recipe, target, { ...layer, adjustment }), live);
  }

  /** Sets one shade by hand, so the sliders above stop moving it. */
  setPin(target: number | WaterSet, position: number, color: Color, live: boolean): void {
    if (this.recipe === null) return;
    const layer = layerOf(this.recipe, target);
    this.change(withLayer(this.recipe, target, { ...layer, pins: { ...layer.pins, [String(position)]: color } }), live);
  }

  releasePins(target: number | WaterSet): void {
    if (this.recipe === null) return;
    this.commit(withLayer(this.recipe, target, { ...layerOf(this.recipe, target), pins: {} }));
  }

  setOther(index: number, color: Color, live: boolean): void {
    if (this.recipe !== null) this.change({ ...this.recipe, other: { ...this.recipe.other, [String(index)]: color } }, live);
  }

  /** Sets the target's sliders so its middle shade takes ``color``, as the server works them out. */
  async setBase(target: number | WaterSet, color: Color): Promise<void> {
    const key = this.key;
    const recipe = this.recipe;
    if (key === null || recipe === null) return;
    await app.guard(async () => {
      const adjustment = await api.baseColor(key, recipe, target, color);
      if (this.key === key) this.setAdjustment(target, adjustment, false);
    });
  }

  resetWhole(): void {
    this.setWhole(NEUTRAL, false);
  }
}

export const editor = new PaletteEditor();
