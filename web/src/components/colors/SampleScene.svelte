<script lang="ts">
  import { colorsText } from "../../lib/messages";
  import { assets, type Sample } from "../../lib/palette/assets.svelte";
  import type { Color, SampleGroup, WaterPalettes } from "../../lib/types";
  import PaletteCanvas from "./PaletteCanvas.svelte";
  import TryObject from "./TryObject.svelte";
  import WindowSample from "./WindowSample.svelte";

  interface Props {
    selection: number;
    palettes: WaterPalettes;
    /** All 256 game colors of the palette shown, for the window sample. */
    palette: Color[];
    /** The panel shows a few pictures; the editor shows the full scene with objects to try. */
    full: boolean;
  }

  let { selection, palettes, palette, full }: Props = $props();
  const WATER_SCALE = 2;

  const ofGroup = (group: SampleGroup): Sample[] => assets.samples.filter((sample) => sample.group === group);
</script>

{#if full}
  <div class="scene">
    <div class="row top">
      {#each ofGroup("ride") as sample (sample.key)}
        <span class="bed holder"><PaletteCanvas sprite={sample.sprite} {palettes} scale={1} animated={false} label={sample.name} fluid={false} /></span>
      {/each}
      <div class="column">
        <PaletteCanvas sprite={assets.tile} {palettes} scale={WATER_SCALE} animated={true} label={colorsText.water} fluid={false} />
        <WindowSample {palette} />
      </div>
    </div>
    <span class="faint">{colorsText.landAtGameSize}</span>
    <div class="row">
      {#each ofGroup("land") as sample (sample.key)}
        <PaletteCanvas sprite={sample.sprite} {palettes} scale={1} animated={false} label={sample.name} fluid={false} />
      {/each}
    </div>
    <span class="faint">{colorsText.sceneryAtGameSize}</span>
    <div class="row bottom">
      {#each ofGroup("scenery") as sample (sample.key)}
        <span class="bed holder"><PaletteCanvas sprite={sample.sprite} {palettes} scale={1} animated={false} label={sample.name} fluid={false} /></span>
      {/each}
      {#each assets.tried as sample (sample.key)}
        <span class="bed holder tried">
          <PaletteCanvas sprite={sample.sprite} {palettes} scale={1} animated={false} label={sample.name} fluid={false} />
          <button type="button" class="window-close untry" aria-label={colorsText.tryRemove(sample.name)} title={colorsText.tryRemove(sample.name)} onclick={() => assets.untry(sample.key)}>✕</button>
        </span>
      {/each}
      <TryObject {selection} />
    </div>
  </div>
{:else}
  <div class="row bottom">
    {#each [...ofGroup("ride"), ...ofGroup("scenery")] as sample (sample.key)}
      <span class="bed holder"><PaletteCanvas sprite={sample.sprite} {palettes} scale={1} animated={false} label={sample.name} fluid={false} /></span>
    {/each}
  </div>
{/if}

<style>
  .scene {
    display: flex;
    flex-direction: column;
    gap: calc(4 * var(--pixel));
  }

  .row {
    display: flex;
    flex-wrap: wrap;
    gap: calc(3 * var(--pixel));
  }

  .top {
    align-items: flex-start;
  }

  .bottom {
    align-items: flex-end;
  }

  .column {
    display: flex;
    flex-direction: column;
    gap: calc(4 * var(--pixel));
  }

  .holder {
    position: relative;
    padding: calc(2 * var(--pixel));
  }

  .untry {
    top: var(--pixel);
    right: var(--pixel);
  }
</style>
