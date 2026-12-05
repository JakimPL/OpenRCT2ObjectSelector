<script lang="ts">
  import { app } from "../../lib/app.svelte";
  import { colors } from "../../lib/colors.svelte";
  import { colorsText, paletteSourceLabels, text } from "../../lib/messages";
  import { editor } from "../../lib/palette-editor.svelte";
  import { assets } from "../../lib/palette/assets.svelte";
  import { NORMAL_WEATHER, fullPalette, rampsOf } from "../../lib/palette/model";
  import type { PaletteCard, RideColor } from "../../lib/types";
  import GroupBox from "../GroupBox.svelte";
  import Window from "../Window.svelte";
  import ColorCells from "./ColorCells.svelte";
  import PaletteCanvas from "./PaletteCanvas.svelte";
  import PaletteChart from "./PaletteChart.svelte";
  import RideColorTable from "./RideColorTable.svelte";
  import SampleScene from "./SampleScene.svelte";

  interface Props {
    selection: number;
    card: PaletteCard;
  }

  let { selection, card }: Props = $props();
  const WATER_SCALE = 2;
  let hoveredRamp = $state<number | null>(null);
  let hoveredColor = $state<RideColor | null>(null);

  let palettes = $derived(card.palettes);
  let palette = $derived(assets.standard === null ? null : fullPalette(assets.standard, palettes, 0));
  let ducks = $derived(palettes.allow_ducks);
  let meta = $derived(
    card.yours !== null
      ? colorsText.metaYours(card.yours.start_name, ducks)
      : colorsText.metaOther(paletteSourceLabels[card.source], card.authors, ducks),
  );
</script>

<Window title={card.name} frame="yellow" page="grey" size="side">
  <div class="panel">
    <div class="decide">
      <button type="button" class="button keep" class:on={card.state === "keep"} aria-pressed={card.state === "keep"} onclick={() => void colors.decide(selection, card, "keep")}>{colorsText.useInPark}<kbd>K</kbd></button>
      <button type="button" class="button reject" class:on={card.state === "reject"} aria-pressed={card.state === "reject"} onclick={() => void colors.decide(selection, card, "reject")}>{text.reject}<kbd>R</kbd></button>
      <button type="button" class="button" class:on={card.own === "undecided"} aria-pressed={card.own === "undecided"} onclick={() => void colors.decide(selection, card, "undecided")}>{text.later}<kbd>L</kbd></button>
    </div>
    <span class="faint">{meta}</span>
    {#if card.adoptable}
      <div class="decide">
        <button type="button" class="button" onclick={() => void colors.adopt(card.key)}>{colorsText.adoptPalette}</button>
        <span class="faint">{colorsText.adoptHint}</span>
      </div>
    {/if}
    <GroupBox title={colorsText.palette}>
      <PaletteChart {palettes} lit={hoveredColor === null ? [] : rampsOf(hoveredColor)} onHover={(ramp) => (hoveredRamp = ramp)} />
    </GroupBox>
    <GroupBox title={colorsText.water}>
      <div class="water">
        <PaletteCanvas sprite={assets.tile} {palettes} scale={WATER_SCALE} animated={true} label={colorsText.water} fluid={false} />
        <div class="sets">
          <span class="faint">{colorsText.waves}</span>
          <ColorCells colors={palettes.waves[NORMAL_WEATHER] ?? []} height={7} />
          <span class="faint">{colorsText.sparkles}</span>
          <ColorCells colors={palettes.sparkles[NORMAL_WEATHER] ?? []} height={7} />
          <span class="faint">{ducks ? colorsText.ducks : colorsText.noDucks}</span>
        </div>
      </div>
    </GroupBox>
    {#if palette !== null}
      <GroupBox title={colorsText.scene}>
        <SampleScene {selection} {palettes} {palette} full={false} />
      </GroupBox>
      <GroupBox title={colorsText.rideColors}>
        <RideColorTable {palette} size="small" ramp={hoveredRamp} hovered={hoveredColor} onHover={(color) => (hoveredColor = color)} />
      </GroupBox>
    {/if}
    <div class="actions">
      {#if card.yours !== null}
        <button type="button" class="button" onclick={() => editor.open(card)}>{colorsText.edit}</button>
        <button type="button" class="button" onclick={() => app.askPaletteDeletion(card.key, card.name)}>{colorsText.deletePalette}</button>
      {:else}
        <button type="button" class="button" onclick={() => void colors.copy(card.key)}>{colorsText.copyAndEdit}</button>
      {/if}
    </div>
  </div>
</Window>

<style>
  .decide,
  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: calc(2 * var(--pixel));
  }

  .water {
    display: flex;
    align-items: center;
    gap: calc(5 * var(--pixel));
  }

  .sets {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }
</style>
