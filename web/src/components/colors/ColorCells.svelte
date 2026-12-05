<script lang="ts">
  import { hex } from "../../lib/palette/model";
  import type { Color } from "../../lib/types";

  interface Props {
    colors: Color[];
    /** Height in game pixels. */
    height: number;
  }

  let { colors, height }: Props = $props();
</script>

<span class="cells" style:height={`calc(${height} * var(--pixel))`} aria-hidden="true">
  {#each colors as color, place (place)}
    <span style:background={hex(color)}></span>
  {/each}
</span>

<style>
  .cells {
    display: flex;
  }

  .cells span {
    flex: 1;
  }
</style>
