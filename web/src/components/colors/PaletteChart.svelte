<script lang="ts">
  import { rampNames } from "../../lib/messages";
  import { RAMPS, hex, rampColors } from "../../lib/palette/model";
  import type { WaterPalettes } from "../../lib/types";

  interface Props {
    palettes: WaterPalettes;
    /** Ramps to mark, such as those a ride color under the pointer draws from. */
    lit: readonly number[];
    onHover: (ramp: number | null) => void;
  }

  let { palettes, lit, onHover }: Props = $props();
</script>

<div class="chart">
  {#each RAMPS as ramp (ramp)}
    <div class="row" role="group" aria-label={rampNames[ramp]} onmouseenter={() => onHover(ramp)} onmouseleave={() => onHover(null)}>
      <span class="name" class:lit={lit.includes(ramp)}>{rampNames[ramp]}</span>
      {#each rampColors(palettes, ramp) as color, shade (shade)}
        <span class="cell" style:background={hex(color)}></span>
      {/each}
    </div>
  {/each}
</div>

<style>
  .chart {
    display: flex;
    flex-direction: column;
  }

  .row {
    display: flex;
    align-items: stretch;
    height: calc(10 * var(--pixel));
  }

  .name {
    flex: 0 0 calc(60 * var(--pixel));
    padding-right: calc(3 * var(--pixel));
    overflow: hidden;
    white-space: nowrap;
    font-family: var(--font-detail);
    line-height: calc(10 * var(--pixel));
  }

  .name.lit {
    color: var(--shade-bright);
    text-shadow: var(--text-outline);
  }

  .cell {
    flex: 1;
  }
</style>
