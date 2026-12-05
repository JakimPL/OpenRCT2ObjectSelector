import { api, ApiError, NOT_FOUND } from "../api";
import { app } from "../app.svelte";
import { recall, remember } from "../storage";
import type { Color, RideColor, RideColorTable, SampleGroup } from "../types";
import { decodeSprite, waterPattern, type IndexedSprite } from "./paint";

/** A picture the previews paint with any palette. */
export interface Sample {
  key: string;
  name: string;
  group: SampleGroup;
  sprite: IndexedSprite;
}

const TRIED_STORAGE = "palette-samples";
const STRIP_WIDTH = 96;
const STRIP_HEIGHT = 8;
const TILE_WIDTH = 64;
const TILE_HEIGHT = 32;

/**
 * What every palette preview shares, read once from the server: the standard palette, the ride colors and the
 * sample pictures, plus the objects this browser chose to try in the scene.
 */
class PaletteAssets {
  standard = $state<Color[] | null>(null);
  rideColors = $state<RideColorTable | null>(null);
  rideColorsMissing = $state(false);
  samples = $state<Sample[]>([]);
  tried = $state<Sample[]>([]);
  readonly strip = waterPattern(STRIP_WIDTH, STRIP_HEIGHT, false);
  readonly tile = waterPattern(TILE_WIDTH, TILE_HEIGHT, true);
  private loading: Promise<void> | null = null;

  /** Every ride color, the original ones first. */
  allRideColors = $derived<RideColor[]>(
    this.rideColors === null ? [] : [...this.rideColors.original, ...this.rideColors.left, ...this.rideColors.right],
  );

  load(): Promise<void> {
    this.loading ??= app.guard(async () => {
      const [standard, samples] = await Promise.all([api.standardPalette(), api.samples()]);
      this.standard = standard;
      this.samples = samples.map((sample) => ({ ...sample, sprite: decodeSprite(sample) }));
      await Promise.all([this.loadRideColors(), this.loadTried()]);
    });
    return this.loading;
  }

  private async loadRideColors(): Promise<void> {
    try {
      this.rideColors = await api.rideColors();
    } catch (error) {
      if (!(error instanceof ApiError) || error.status !== NOT_FOUND) throw error;
      this.rideColorsMissing = true;
    }
  }

  private async loadTried(): Promise<void> {
    const keys = recall(TRIED_STORAGE, { keys: [] as string[] }).keys;
    const found = await Promise.all(keys.map((key) => this.fetchSample(key)));
    this.tried = found.filter((sample): sample is Sample => sample !== null);
  }

  /** Reads an object's picture; an object that left the library, or has no picture, gives ``null``. */
  private async fetchSample(key: string): Promise<Sample | null> {
    try {
      const sample = await api.sample(key);
      return { ...sample, sprite: decodeSprite(sample) };
    } catch (error) {
      if (error instanceof ApiError && error.status === NOT_FOUND) return null;
      throw error;
    }
  }

  async tryObject(key: string): Promise<void> {
    if (this.tried.some((sample) => sample.key === key)) return;
    await app.guard(async () => {
      const sample = await this.fetchSample(key);
      if (sample === null) return;
      this.tried = [...this.tried, sample];
      this.storeTried();
    });
  }

  untry(key: string): void {
    this.tried = this.tried.filter((sample) => sample.key !== key);
    this.storeTried();
  }

  private storeTried(): void {
    remember(TRIED_STORAGE, { keys: this.tried.map((sample) => sample.key) });
  }
}

export const assets = new PaletteAssets();
