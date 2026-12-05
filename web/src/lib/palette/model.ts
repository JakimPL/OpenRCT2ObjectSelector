import type { Adjustment, Color, Layer, PaletteRecipe, RideColor, WaterPalettes, WaterSet } from "../types";

export const PALETTE_SIZE = 256;
export const GENERAL_START = 10;
export const RAMP_COUNT = 18;
export const SHADES_PER_RAMP = 12;
export const RAMP_END = GENERAL_START + RAMP_COUNT * SHADES_PER_RAMP;
export const SET_SIZE = 15;
export const MIDDLE_SHADE = 6;
export const MIDDLE_SET_COLOR = 7;
export const NORMAL_WEATHER = 0;
/** Game colors outside the ramps that a palette may set: four extra colors and the three of the rails. */
export const OTHER_INDICES: readonly number[] = [226, 227, 228, 229, 240, 241, 242];
export const RAMPS: readonly number[] = Array.from({ length: RAMP_COUNT }, (_, ramp) => ramp);
export const WATER_SETS: readonly WaterSet[] = ["waves", "sparkles"];
export const HUE_LIMIT = 180;
export const PERCENT_LIMIT = 100;

/** The game cycles waves through these five indices and sparkles through the next five. */
const WAVE_INDEX = 230;
const SPARKLE_INDEX = 235;
const ANIMATED_COLORS = 5;
const ANIMATION_STEP = 3;

export const NEUTRAL: Adjustment = { hue: 0, saturation: 0, lightness: 0, contrast: 0, warmth: 0 };
export const UNTOUCHED: Layer = { adjustment: NEUTRAL, pins: {} };

/** What the Adjust panel works on: the whole palette, the water, one ramp, or the colors outside the ramps. */
export type EditItem = "whole" | "water" | "other" | number;

export type Mood = "warm" | "cool" | "faded" | "vivid" | "dusk" | "bright";

/** Mood presets set only the whole palette's sliders. */
export const MOODS: Record<Mood, Adjustment> = {
  warm: { ...NEUTRAL, warmth: 30, saturation: 10 },
  cool: { ...NEUTRAL, warmth: -30 },
  faded: { ...NEUTRAL, saturation: -45, contrast: -15 },
  vivid: { ...NEUTRAL, saturation: 40, contrast: 10 },
  dusk: { ...NEUTRAL, lightness: -15, warmth: 20, saturation: -10, hue: -8 },
  bright: { ...NEUTRAL, lightness: 15, contrast: -5 },
};

/** Object listings whose pictures can be tried in the preview scene. */
export type TryListing = "scenery_small" | "scenery_large" | "scenery_wall" | "ride" | "shop" | "footpath_surface";

export function isNeutral(adjustment: Adjustment): boolean {
  return Object.values(adjustment).every((value) => value === 0);
}

export function isUntouched(layer: Layer): boolean {
  return isNeutral(layer.adjustment) && Object.keys(layer.pins).length === 0;
}

export function hex(color: Color): string {
  return `#${color.map((channel) => channel.toString(16).padStart(2, "0")).join("")}`;
}

export function parseHex(text: string): Color {
  const value = Number.parseInt(text.slice(1), 16);
  return [(value >> 16) & 255, (value >> 8) & 255, value & 255];
}

export function generalColor(palettes: WaterPalettes, index: number): Color {
  return palettes.general[index - GENERAL_START] ?? [0, 0, 0];
}

export function rampColors(palettes: WaterPalettes, ramp: number): Color[] {
  const start = GENERAL_START + ramp * SHADES_PER_RAMP;
  return Array.from({ length: SHADES_PER_RAMP }, (_, shade) => generalColor(palettes, start + shade));
}

/** The ramp a game palette index belongs to, or ``null`` outside the ramps. */
export function rampOf(index: number): number | null {
  return index >= GENERAL_START && index < RAMP_END ? Math.floor((index - GENERAL_START) / SHADES_PER_RAMP) : null;
}

/** The ramps a ride color takes its shades from. */
export function rampsOf(color: RideColor): number[] {
  return [...new Set(color.shades.map(rampOf).filter((ramp): ramp is number => ramp !== null))];
}

/** All 256 game colors with the palette laid over the standard ones, and the water at animation step ``frame``. */
export function fullPalette(standard: Color[], palettes: WaterPalettes, frame: number): Color[] {
  const colors = standard.slice();
  palettes.general.forEach((color, position) => (colors[GENERAL_START + position] = color));
  const waves = palettes.waves[NORMAL_WEATHER] ?? [];
  const sparkles = palettes.sparkles[NORMAL_WEATHER] ?? [];
  for (let step = 0; step < ANIMATED_COLORS; step += 1) {
    const wave = waves[(frame + step * ANIMATION_STEP) % SET_SIZE];
    const sparkle = sparkles[(frame * 2 + step * ANIMATION_STEP) % SET_SIZE];
    if (wave !== undefined) colors[WAVE_INDEX + step] = wave;
    if (sparkle !== undefined) colors[SPARKLE_INDEX + step] = sparkle;
  }
  return colors;
}

export function shadeColors(palette: Color[], color: RideColor): Color[] {
  return color.shades.map((index) => palette[index] ?? [0, 0, 0]);
}

/** A ride color drawn as the game draws a button of it: the middle shade, lit on top and shaded below. */
export function rideColorStyle(palette: Color[], color: RideColor): string {
  const shades = shadeColors(palette, color);
  const at = (shade: number): string => hex(shades[shade] ?? [0, 0, 0]);
  return `background: ${at(MIDDLE_SHADE)}; box-shadow: inset 2px 2px 0 ${at(9)}, inset -2px -2px 0 ${at(3)}`;
}

export function layerOf(recipe: PaletteRecipe, target: number | WaterSet): Layer {
  return typeof target === "number" ? (recipe.ramps[String(target)] ?? UNTOUCHED) : recipe[target];
}

/** The recipe with ``layer`` on ``target``; an untouched ramp leaves the recipe, as the server stores it. */
export function withLayer(recipe: PaletteRecipe, target: number | WaterSet, layer: Layer): PaletteRecipe {
  if (typeof target !== "number") return { ...recipe, [target]: layer };
  const { [String(target)]: _, ...ramps } = recipe.ramps;
  return { ...recipe, ramps: isUntouched(layer) ? ramps : { ...ramps, [String(target)]: layer } };
}

/** Whether the recipe changes anything about the item, so the Edit list marks it and its Reset is offered. */
export function isEdited(recipe: PaletteRecipe, item: EditItem, startDucks: boolean): boolean {
  if (item === "whole") return !isNeutral(recipe.whole);
  if (item === "other") return Object.keys(recipe.other).length > 0;
  if (item === "water") {
    return !isUntouched(recipe.waves) || !isUntouched(recipe.sparkles) || recipe.automatic_weather || recipe.allow_ducks !== startDucks;
  }
  return !isUntouched(layerOf(recipe, item));
}

/** The recipe with every edit of the item undone. */
export function resetItem(recipe: PaletteRecipe, item: EditItem, startDucks: boolean): PaletteRecipe {
  if (item === "whole") return { ...recipe, whole: NEUTRAL };
  if (item === "other") return { ...recipe, other: {} };
  if (item === "water") {
    return { ...recipe, waves: UNTOUCHED, sparkles: UNTOUCHED, automatic_weather: false, allow_ducks: startDucks };
  }
  return withLayer(recipe, item, UNTOUCHED);
}
