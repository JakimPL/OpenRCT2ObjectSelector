<script lang="ts">
  import { colorsText, rampNames, rideColorNames } from "../../lib/messages";
  import { assets } from "../../lib/palette/assets.svelte";
  import { rampsOf, rideColorStyle, shadeColors } from "../../lib/palette/model";
  import type { Color, RideColor } from "../../lib/types";
  import ColorCells from "./ColorCells.svelte";

  interface Props {
    /** All 256 game colors of the palette shown. */
    palette: Color[];
    size: "small" | "large";
    /** A ramp to highlight: every ride color drawing from it lights up and the others dim. */
    ramp: number | null;
    /** The ride color under the pointer, shared with the ramps that highlight it. */
    hovered: RideColor | null;
    onHover: (color: RideColor | null) => void;
  }

  let { palette, size, ramp, hovered, onHover }: Props = $props();
  const ORIGINAL_COUNT = 32;
  const INFO_COLOR = 13;

  let table = $derived(assets.rideColors);
  let blocks = $derived(
    table === null
      ? []
      : [
          { name: "left", label: colorsText.addedColors, columns: 5, original: false, colors: table.left },
          { name: "original", label: colorsText.originalColors, columns: 8, original: true, colors: table.original },
          { name: "right", label: colorsText.addedColors, columns: 5, original: false, colors: table.right },
        ],
  );
  let info = $derived(hovered ?? table?.original[INFO_COLOR] ?? null);

  function nameOf(color: RideColor): string {
    return rideColorNames[color.identifier] ?? color.identifier;
  }

  function describe(color: RideColor): string {
    return colorsText.colorInfo(nameOf(color), color.color < ORIGINAL_COUNT);
  }

  function lit(color: RideColor): boolean {
    return (ramp !== null && rampsOf(color).includes(ramp)) || hovered?.color === color.color;
  }
</script>

<div class="frame {size}">
  {#if table === null}
    <p class="faint">{assets.rideColorsMissing ? colorsText.noRideColors : colorsText.loading}</p>
  {:else}
  <div class="table">
    {#each blocks as block (block.name)}
      <div class="block">
        {#if size === "large"}<span class="label">{block.label}</span>{/if}
        <div class="grid" class:original={block.original} style:grid-template-columns={`repeat(${block.columns}, var(--swatch-width))`}>
          {#each block.colors as color (color.color)}
            <button
              type="button"
              class="swatch"
              class:lit={lit(color)}
              class:dim={ramp !== null && !lit(color)}
              style={rideColorStyle(palette, color)}
              aria-label={nameOf(color)}
              title={nameOf(color)}
              onmouseenter={() => onHover(color)}
              onmouseleave={() => onHover(null)}
              onfocus={() => onHover(color)}
              onblur={() => onHover(null)}
            ></button>
          {/each}
        </div>
      </div>
    {/each}
  </div>
  {/if}
</div>
{#if size === "large"}
  <div class="info inset">
    <span class="lines" style:--lines={1}>{info === null ? "" : describe(info)}</span>
    <ColorCells colors={info === null ? [] : shadeColors(palette, info)} height={11} />
    <span class="faint lines" style:--lines={2}>{info === null ? "" : colorsText.shadesFrom(rampsOf(info).map((item) => rampNames[item] ?? ""))}</span>
  </div>
  <p class="faint">{colorsText.rideColorsHint}</p>
{:else}
  <p class="faint lines" style:--lines={3}>
    {hovered === null ? colorsText.pointAtColor : `${describe(hovered)}. ${colorsText.shadesFrom(rampsOf(hovered).map((item) => rampNames[item] ?? ""))}`}
  </p>
{/if}

<style>
  /* Always as tall as the color grids, so the table takes the same room while it loads. */
  .frame {
    display: flex;
    align-items: center;
    justify-content: center;
    height: calc(4 * var(--swatch-height) + 3 * var(--swatch-gap) + 6 * var(--pixel) + var(--label-room));
  }

  .table {
    display: flex;
    justify-content: center;
    gap: var(--block-gap);
  }

  .small {
    --label-room: 0px;
    --block-gap: calc(4 * var(--pixel));
    --swatch-width: calc(8 * var(--pixel));
    --swatch-height: calc(8 * var(--pixel));
    --swatch-gap: var(--pixel);
  }

  .large {
    --label-room: calc(var(--reading-line) + 3 * var(--pixel));
    --block-gap: calc(7 * var(--pixel));
    --swatch-width: calc(14 * var(--pixel));
    --swatch-height: calc(13 * var(--pixel));
    --swatch-gap: calc(2 * var(--pixel));
  }

  .block {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: calc(3 * var(--pixel));
  }

  .label {
    font-family: var(--font-detail);
    line-height: var(--reading-line);
  }

  .grid {
    display: grid;
    gap: var(--swatch-gap);
    padding: calc(2 * var(--pixel));
    background: var(--shade-mid-dark);
    box-shadow: var(--bevel-inset);
  }

  .grid.original {
    background: var(--shade-dark);
  }

  .swatch {
    width: var(--swatch-width);
    height: var(--swatch-height);
    padding: 0;
    border: 0;
  }

  .swatch.lit {
    outline: var(--pixel) solid var(--attention);
    outline-offset: var(--pixel);
    z-index: 1;
  }

  .swatch.dim {
    opacity: 0.35;
  }

  .info {
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
    padding: calc(4 * var(--pixel)) calc(5 * var(--pixel));
  }

  p {
    margin: 0;
  }
</style>
