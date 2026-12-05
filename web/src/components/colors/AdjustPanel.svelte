<script lang="ts">
  import { colorsText, moodNames, rampNames, rideColorNames } from "../../lib/messages";
  import { editor } from "../../lib/palette-editor.svelte";
  import { assets } from "../../lib/palette/assets.svelte";
  import {
    MIDDLE_SET_COLOR,
    MIDDLE_SHADE,
    MOODS,
    NORMAL_WEATHER,
    OTHER_INDICES,
    SET_SIZE,
    SHADES_PER_RAMP,
    WATER_SETS,
    generalColor,
    hex,
    isEdited,
    layerOf,
    parseHex,
    rampColors,
    rampsOf,
    resetItem,
    rideColorStyle,
    type Mood,
  } from "../../lib/palette/model";
  import type { Color, PaletteRecipe, WaterPalettes, WaterSet } from "../../lib/types";
  import GroupBox from "../GroupBox.svelte";
  import ColorCells from "./ColorCells.svelte";
  import ShadeStrip from "./ShadeStrip.svelte";
  import SliderStack from "./SliderStack.svelte";

  interface Props {
    palettes: WaterPalettes;
    recipe: PaletteRecipe;
    /** All 256 game colors of the palette being edited, for the ride colors made from a ramp. */
    palette: Color[];
    startDucks: boolean;
  }

  let { palettes, recipe, palette, startDucks }: Props = $props();
  const MOOD_NAMES = Object.keys(MOODS) as Mood[];
  const SHADE_POSITIONS = Array.from({ length: SHADES_PER_RAMP }, (_, shade) => shade);
  const SET_POSITIONS = Array.from({ length: SET_SIZE }, (_, position) => position);
  const BAD_WEATHER = [1, 2];

  let item = $derived(editor.item);
  let target = $derived(editor.target);
  let title = $derived(
    typeof item === "number"
      ? colorsText.rampTitle(rampNames[item] ?? "")
      : { whole: colorsText.wholePalette, water: colorsText.water, other: colorsText.otherColors }[item],
  );
  let resetLabel = $derived(
    typeof item === "number"
      ? colorsText.resetRamp
      : { whole: colorsText.resetWhole, water: colorsText.resetWater, other: colorsText.resetOther }[item],
  );
  let layer = $derived(target === null ? null : layerOf(recipe, target));
  let pinned = $derived(
    new Set(item === "other" ? Object.keys(recipe.other).map(Number) : Object.keys(layer?.pins ?? {}).map(Number)),
  );
  let shades = $derived.by((): { colors: Color[]; positions: number[] } => {
    if (typeof item === "number") return { colors: rampColors(palettes, item), positions: SHADE_POSITIONS };
    if (item === "other") return { colors: OTHER_INDICES.map((index) => generalColor(palettes, index)), positions: [...OTHER_INDICES] };
    if (item === "water") return { colors: palettes[editor.waterSet][NORMAL_WEATHER] ?? [], positions: SET_POSITIONS };
    return { colors: [], positions: [] };
  });
  let base = $derived(
    typeof item === "number" ? shades.colors[MIDDLE_SHADE] : item === "water" ? shades.colors[MIDDLE_SET_COLOR] : undefined,
  );
  let users = $derived(typeof item === "number" ? assets.allRideColors.filter((color) => rampsOf(color).includes(item)) : []);

  function pick(position: number, color: Color, live: boolean): void {
    if (item === "other") editor.setOther(position, color, live);
    else if (target !== null) editor.setPin(target, position, color, live);
  }

  function setBase(event: Event & { currentTarget: HTMLInputElement }): void {
    if (target !== null) void editor.setBase(target, parseHex(event.currentTarget.value));
  }

  const setNames: Record<WaterSet, string> = { waves: colorsText.waves, sparkles: colorsText.sparkles };
</script>

<section class="window adjust">
  <div class="window-caption"><h3 class="window-title">{title}</h3></div>
  <div class="window-page body">
    {#if item === "water"}
      <div class="segmented" role="radiogroup" aria-label={colorsText.water}>
        {#each WATER_SETS as waterSet (waterSet)}
          <button type="button" role="radio" aria-checked={editor.waterSet === waterSet} onclick={() => editor.chooseWaterSet(waterSet)}>{setNames[waterSet]}</button>
        {/each}
      </div>
    {/if}
    {#if item === "whole"}
      <GroupBox title={colorsText.moods}>
        <div class="moods">
          {#each MOOD_NAMES as mood (mood)}
            <button type="button" class="button" onclick={() => editor.setWhole(MOODS[mood], false)}>{moodNames[mood]}</button>
          {/each}
        </div>
      </GroupBox>
      <SliderStack adjustment={recipe.whole} onChange={(adjustment, live) => editor.setWhole(adjustment, live)} />
    {/if}
    {#if base !== undefined && layer !== null && target !== null}
      {@const layerTarget = target}
      <div class="base">
        <span>{colorsText.baseColor}</span>
        <label class="swatch" style:background={hex(base)}>
          <input type="color" value={hex(base)} aria-label={colorsText.baseColor} onchange={setBase} />
        </label>
        <span class="faint lines" style:--lines={2}>{colorsText.baseColorHint}</span>
      </div>
      <SliderStack adjustment={layer.adjustment} onChange={(adjustment, live) => editor.setAdjustment(layerTarget, adjustment, live)} />
    {/if}
    {#if item !== "whole"}
      <GroupBox title={item === "water" ? (editor.waterSet === "waves" ? colorsText.waveShades : colorsText.sparkleShades) : colorsText.shades}>
        <ShadeStrip colors={shades.colors} positions={shades.positions} {pinned} onPick={pick} />
        <span class="faint">{colorsText.shadesHint}</span>
        {#if item !== "other"}
          <button type="button" class="button start" disabled={pinned.size === 0} onclick={() => target !== null && editor.releasePins(target)}>{colorsText.releasePins}</button>
        {/if}
      </GroupBox>
    {/if}
    {#if item === "water"}
      <GroupBox title={colorsText.weatherColors}>
        <label class="check">
          <input type="checkbox" checked={recipe.automatic_weather} onchange={(event) => editor.commit({ ...recipe, automatic_weather: event.currentTarget.checked })} />
          {colorsText.automaticWeather}
        </label>
        <span class="faint">{colorsText.automaticHint}</span>
        {#each BAD_WEATHER as level (level)}
          <span class="faint">{colorsText.weatherNames[level]}</span>
          <ColorCells colors={palettes[editor.waterSet][level] ?? []} height={7} />
        {/each}
      </GroupBox>
      <label class="check">
        <input type="checkbox" checked={recipe.allow_ducks} onchange={(event) => editor.commit({ ...recipe, allow_ducks: event.currentTarget.checked })} />
        {colorsText.ducksOnWater}
      </label>
    {/if}
    {#if typeof item === "number"}
      <GroupBox title={colorsText.usedByRideColors}>
        <div class="users">
          {#each users as color (color.color)}
            <span class="user" style={rideColorStyle(palette, color)} title={rideColorNames[color.identifier]}></span>
          {/each}
        </div>
        <span class="faint lines" style:--lines={3}>
          {users.length > 0 ? `${users.map((color) => rideColorNames[color.identifier] ?? color.identifier).join(", ")}.` : colorsText.noRideColorUses}
        </span>
      </GroupBox>
    {/if}
    <button type="button" class="button start" disabled={!isEdited(recipe, item, startDucks)} onclick={() => editor.commit(resetItem(recipe, item, startDucks))}>{resetLabel}</button>
    <span class="faint">{colorsText.layersHint}</span>
  </div>
</section>

<style>
  .adjust {
    min-height: 0;
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: calc(5 * var(--pixel));
    padding: calc(4 * var(--pixel));
    overflow-y: auto;
  }

  .moods,
  .users {
    display: flex;
    flex-wrap: wrap;
    gap: calc(2 * var(--pixel));
  }

  .base {
    display: grid;
    grid-template-columns: calc(52 * var(--pixel)) calc(32 * var(--pixel)) minmax(0, 1fr);
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .swatch {
    position: relative;
    height: calc(14 * var(--pixel));
    cursor: pointer;
    box-shadow: var(--bevel-raised);
  }

  .swatch input {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    opacity: 0;
    cursor: pointer;
  }

  .check {
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .users {
    min-height: calc(10 * var(--pixel));
  }

  .start {
    align-self: flex-start;
  }

  .user {
    width: calc(10 * var(--pixel));
    height: calc(10 * var(--pixel));
  }
</style>
