<script lang="ts">
  import { colorsText } from "../../lib/messages";
  import { assets } from "../../lib/palette/assets.svelte";
  import { hex, shadeColors } from "../../lib/palette/model";
  import type { Color } from "../../lib/types";

  interface Props {
    palette: Color[];
  }

  let { palette }: Props = $props();
  /** The game draws its windows with ride colors too: grey frames and dark green pages, here. */
  const FRAME_COLOR = 1;
  const PAGE_COLOR = 12;

  function shades(color: number): string[] {
    const found = assets.allRideColors.find((item) => item.color === color);
    return found === undefined ? [] : shadeColors(palette, found).map(hex);
  }

  let frame = $derived(shades(FRAME_COLOR));
  let page = $derived(shades(PAGE_COLOR));
  const bevel = (fill: string | undefined, light: string | undefined, dark: string | undefined): string =>
    `background: ${fill}; box-shadow: inset -2px -2px 0 ${dark}, inset 2px 2px 0 ${light}`;
</script>

{#if frame.length > 0 && page.length > 0}
  <div class="window-sample" style={bevel(frame[7], frame[8], frame[5])}>
    <div class="caption" style:background={frame[4]}>{colorsText.windowSample}</div>
    <div class="page" style={bevel(page[7], page[8], page[5])}>
      <span>{colorsText.windowSampleText}</span>
      <span class="button-sample" style={bevel(page[7], page[9], page[5])}>{colorsText.windowSampleButton}</span>
    </div>
  </div>
{/if}

<style>
  .window-sample {
    width: calc(100 * var(--pixel));
    padding: var(--pixel);
  }

  .caption {
    padding: var(--pixel);
    text-align: center;
    color: var(--paper);
    text-shadow: var(--text-outline);
  }

  .page {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
    padding: calc(3 * var(--pixel));
    font-family: var(--font-detail);
  }

  .button-sample {
    align-self: flex-start;
    padding: var(--pixel) calc(4 * var(--pixel));
  }
</style>
