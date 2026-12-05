<script lang="ts">
  import { assets } from "../../lib/palette/assets.svelte";
  import { fullPalette } from "../../lib/palette/model";
  import { paint, type IndexedSprite } from "../../lib/palette/paint";
  import { ticker } from "../../lib/palette/ticker.svelte";
  import type { WaterPalettes } from "../../lib/types";
  import { onScreen } from "../../lib/visible";

  interface Props {
    sprite: IndexedSprite;
    palettes: WaterPalettes;
    scale: number;
    /** Whether the water in the picture ripples. */
    animated: boolean;
    label: string;
    /** Stretches the picture to the width of its box. */
    fluid: boolean;
  }

  let { sprite, palettes, scale, animated, label, fluid }: Props = $props();
  let canvas: HTMLCanvasElement;
  /** Water ripples only while the picture is on screen. */
  let shown = $state(false);
  let moving = $derived(animated && shown);

  $effect(() => (moving ? ticker.watch() : undefined));

  $effect(() => {
    const standard = assets.standard;
    if (standard === null) return;
    paint(canvas, sprite, fullPalette(standard, palettes, moving ? ticker.frame : 0), scale);
  });
</script>

<canvas
  bind:this={canvas}
  use:onScreen={(visible) => (shown = visible)}
  class="sprite"
  class:fluid
  aria-label={label}
  style:width={fluid ? undefined : `${sprite.width * scale}px`}
  style:height={`${sprite.height * scale}px`}
></canvas>

<style>
  canvas {
    display: block;
    flex: none;
  }

  .fluid {
    width: 100%;
  }
</style>
