<script lang="ts">
  import { RAMP_COUNT, SHADES_PER_RAMP, rampColors } from "../../lib/palette/model";
  import type { WaterPalettes } from "../../lib/types";

  interface Props {
    palettes: WaterPalettes;
  }

  let { palettes }: Props = $props();
  let canvas: HTMLCanvasElement;

  /** Draws one column per ramp, lightest shade on top, one pixel per shade; CSS scales it up crisply. */
  $effect(() => {
    const context = canvas.getContext("2d");
    if (context === null) return;
    const image = context.createImageData(RAMP_COUNT, SHADES_PER_RAMP);
    for (let ramp = 0; ramp < RAMP_COUNT; ramp += 1) {
      rampColors(palettes, ramp).forEach((color, shade) => {
        const offset = ((SHADES_PER_RAMP - 1 - shade) * RAMP_COUNT + ramp) * 4;
        image.data.set([...color, 255], offset);
      });
    }
    context.putImageData(image, 0, 0);
  });
</script>

<canvas bind:this={canvas} class="sprite bed" width={RAMP_COUNT} height={SHADES_PER_RAMP} aria-hidden="true"></canvas>

<style>
  canvas {
    display: block;
    width: 100%;
    height: calc(48 * var(--pixel));
    padding: var(--pixel);
  }
</style>
