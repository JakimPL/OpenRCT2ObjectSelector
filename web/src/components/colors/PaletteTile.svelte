<script lang="ts">
  import { colorsText, paletteSourceLabels, text } from "../../lib/messages";
  import { assets } from "../../lib/palette/assets.svelte";
  import type { PaletteCard } from "../../lib/types";
  import type { Flash } from "../objects/decisions";
  import PaletteCanvas from "./PaletteCanvas.svelte";
  import PaletteWall from "./PaletteWall.svelte";

  interface Props {
    card: PaletteCard;
    open: boolean;
    flash: Flash | null;
    onOpen: () => void;
  }

  let { card, open, flash, onOpen }: Props = $props();
  const STRIP_SCALE = 2;
</script>

<button
  type="button"
  class="tile {flash ? `flash-${flash}` : ''}"
  class:open
  class:ring-own-keep={card.state === "keep"}
  class:ring-own-reject={card.state === "reject"}
  aria-label={card.name}
  aria-pressed={open}
  onclick={onOpen}
>
  <PaletteWall palettes={card.palettes} />
  <PaletteCanvas sprite={assets.strip} palettes={card.palettes} scale={STRIP_SCALE} animated={true} label={colorsText.water} fluid={true} />
  <span class="name">{card.name}</span>
  <span class="badges">
    <span class="badge" class:colors={card.source === "built_in"} class:yours={card.source === "yours"}>{paletteSourceLabels[card.source]}</span>
    {#if card.state === "keep"}<span class="badge park">{colorsText.inPark}</span>{/if}
    {#if card.state === "reject"}<span class="badge">{text.rejected}</span>{/if}
    {#if card.adoptable}<span class="badge yours">{text.madeWithSelector}</span>{/if}
  </span>
</button>

<style>
  .tile {
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
    padding: calc(3 * var(--pixel));
    border: 0;
    color: var(--ink);
    text-align: left;
    background: var(--shade-light);
    box-shadow: var(--bevel-raised);
  }

  .tile.open {
    box-shadow:
      var(--bevel-raised),
      0 0 0 var(--pixel) var(--ink),
      0 0 0 calc(3 * var(--pixel)) var(--attention);
  }

  .name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  /* Two lines are always reserved, so a badge coming or going never changes the tile's height. */
  .badges {
    display: flex;
    flex-wrap: wrap;
    align-content: flex-start;
    gap: calc(2 * var(--pixel));
    height: calc(2 * var(--text-line) + 2 * var(--pixel));
    overflow: hidden;
  }

  .badge.park {
    color: var(--paper);
    background: var(--keep);
  }
</style>
