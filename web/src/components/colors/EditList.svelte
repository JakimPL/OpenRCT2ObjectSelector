<script lang="ts">
  import { colorsText, rampNames } from "../../lib/messages";
  import { editor } from "../../lib/palette-editor.svelte";
  import { MIDDLE_SHADE, NORMAL_WEATHER, OTHER_INDICES, RAMPS, generalColor, isEdited, rampColors, type EditItem } from "../../lib/palette/model";
  import type { Color, PaletteRecipe, WaterPalettes } from "../../lib/types";
  import ColorCells from "./ColorCells.svelte";

  interface Props {
    palettes: WaterPalettes;
    recipe: PaletteRecipe;
    startDucks: boolean;
    /** Ramps to mark, such as those the ride color under the pointer draws from. */
    lit: readonly number[];
    onHover: (ramp: number | null) => void;
  }

  let { palettes, recipe, startDucks, lit, onHover }: Props = $props();
  const STRIP_LENGTH = 12;
  const WHOLE_STEP = 5;

  interface Entry {
    item: EditItem;
    label: string;
    strip: Color[];
  }

  /** A sample of middle shades across the ramps stands for the whole palette. */
  function wholeStrip(): Color[] {
    return Array.from({ length: STRIP_LENGTH }, (_, place) => rampColors(palettes, (place * WHOLE_STEP) % RAMPS.length)[MIDDLE_SHADE] ?? [0, 0, 0]);
  }

  let entries = $derived<Entry[]>([
    { item: "whole", label: colorsText.wholePalette, strip: wholeStrip() },
    { item: "water", label: colorsText.water, strip: (palettes.waves[NORMAL_WEATHER] ?? []).slice(0, STRIP_LENGTH) },
    ...RAMPS.map((ramp) => ({ item: ramp, label: rampNames[ramp] ?? "", strip: rampColors(palettes, ramp) })),
    { item: "other", label: colorsText.otherColors, strip: OTHER_INDICES.map((index) => generalColor(palettes, index)) },
  ]);
</script>

<ul class="list items">
  {#each entries as entry (entry.item)}
    <li>
      <button
        type="button"
        class="filter entry"
        class:lit={typeof entry.item === "number" && lit.includes(entry.item)}
        aria-pressed={editor.item === entry.item}
        onclick={() => editor.choose(entry.item)}
        onmouseenter={() => onHover(typeof entry.item === "number" ? entry.item : null)}
        onmouseleave={() => onHover(null)}
      >
        <span class="label">{entry.label}</span>
        <span class="dot" class:off={!isEdited(recipe, entry.item, startDucks)} title={colorsText.edited}></span>
        <span class="strip"><ColorCells colors={entry.strip} height={6} /></span>
      </button>
    </li>
  {/each}
</ul>

<style>
  .items {
    flex: 1;
    min-height: 0;
    margin: 0;
    overflow-y: auto;
    list-style: none;
  }

  .entry {
    width: 100%;
  }

  .entry.lit {
    outline: var(--pixel) solid var(--attention);
    outline-offset: calc(-1 * var(--pixel));
  }

  .label {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .dot {
    flex: none;
    width: calc(4 * var(--pixel));
    height: calc(4 * var(--pixel));
    background: var(--attention);
    box-shadow: 0 0 0 var(--pixel) var(--ink);
  }

  .dot.off {
    visibility: hidden;
  }

  .strip {
    flex: 0 0 calc(40 * var(--pixel));
    display: flex;
    flex-direction: column;
    box-shadow: 0 0 0 var(--pixel) var(--ink);
  }
</style>
