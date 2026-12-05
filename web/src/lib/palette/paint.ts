import type { Color, SampleSprite } from "../types";

/** A picture in game palette indices; index 0 is transparent. */
export interface IndexedSprite {
  width: number;
  height: number;
  pixels: Uint8Array;
}

export function decodeSprite(sample: SampleSprite): IndexedSprite {
  const raw = atob(sample.pixels);
  const pixels = new Uint8Array(raw.length);
  for (let index = 0; index < raw.length; index += 1) pixels[index] = raw.charCodeAt(index);
  return { width: sample.width, height: sample.height, pixels };
}

const PATTERN_SEED = 7;
const RANDOM_MULTIPLIER = 16807;
const RANDOM_MODULUS = 2147483647;
const SPARKLE_PERCENT = 7;
const FIRST_WAVE = 230;
const FIRST_SPARKLE = 235;
const ANIMATED_COLORS = 5;

/**
 * A patch of moving water drawn with the animated indices, so painting it at each step makes it ripple.
 *
 * A ``diamond`` patch has the shape of one map tile; otherwise the patch fills its rectangle.
 */
export function waterPattern(width: number, height: number, diamond: boolean): IndexedSprite {
  const pixels = new Uint8Array(width * height);
  let seed = PATTERN_SEED;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const outside = Math.abs(x - width / 2 + 0.5) / (width / 2) + Math.abs(y - height / 2 + 0.5) / (height / 2) > 1;
      if (diamond && outside) continue;
      seed = (seed * RANDOM_MULTIPLIER) % RANDOM_MODULUS;
      const sparkle = seed % 100 < SPARKLE_PERCENT;
      pixels[y * width + x] = sparkle
        ? FIRST_SPARKLE + (seed % ANIMATED_COLORS)
        : FIRST_WAVE + (((x >> 2) + (y >> 1)) % ANIMATED_COLORS);
    }
  }
  return { width, height, pixels };
}

/** Paints the sprite into the canvas at a whole-number scale, looking each index up in ``palette``. */
export function paint(canvas: HTMLCanvasElement, sprite: IndexedSprite, palette: Color[], scale: number): void {
  const width = sprite.width * scale;
  const height = sprite.height * scale;
  if (canvas.width !== width) canvas.width = width;
  if (canvas.height !== height) canvas.height = height;
  const context = canvas.getContext("2d");
  if (context === null || width === 0 || height === 0) return;
  const image = context.createImageData(width, height);
  const data = image.data;
  for (let y = 0; y < height; y += 1) {
    const row = Math.floor(y / scale) * sprite.width;
    for (let x = 0; x < width; x += 1) {
      const index = sprite.pixels[row + Math.floor(x / scale)] ?? 0;
      if (index === 0) continue;
      const color = palette[index];
      if (color === undefined) continue;
      const offset = (y * width + x) * 4;
      data[offset] = color[0];
      data[offset + 1] = color[1];
      data[offset + 2] = color[2];
      data[offset + 3] = 255;
    }
  }
  context.putImageData(image, 0, 0);
}
