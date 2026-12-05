<script lang="ts">
  import { colors } from "../../lib/colors.svelte";
  import { colorsText, text } from "../../lib/messages";
  import { editor, type PreviewTab } from "../../lib/palette-editor.svelte";
  import { assets } from "../../lib/palette/assets.svelte";
  import { fullPalette, rampsOf } from "../../lib/palette/model";
  import type { PaletteRecipe, RideColor, WaterPalettes } from "../../lib/types";
  import AdjustPanel from "./AdjustPanel.svelte";
  import EditList from "./EditList.svelte";
  import RideColorTable from "./RideColorTable.svelte";
  import SampleScene from "./SampleScene.svelte";

  interface Props {
    selection: number;
    palettes: WaterPalettes;
    shown: WaterPalettes;
    start: WaterPalettes;
    recipe: PaletteRecipe;
  }

  let { selection, palettes, shown, start, recipe }: Props = $props();
  const TABS: PreviewTab[] = ["scene", "ride"];
  const tabNames: Record<PreviewTab, string> = { scene: colorsText.scene, ride: colorsText.rideColors };
  let hoveredRamp = $state<number | null>(null);
  let hoveredColor = $state<RideColor | null>(null);

  let card = $derived(colors.cards.find((item) => item.key === editor.key) ?? null);
  let editPalette = $derived(assets.standard === null ? null : fullPalette(assets.standard, palettes, 0));
  let shownPalette = $derived(assets.standard === null ? null : fullPalette(assets.standard, shown, 0));
  let activeRamp = $derived(hoveredRamp ?? (typeof editor.item === "number" ? editor.item : null));

  function done(): void {
    const key = editor.key;
    editor.close();
    if (key !== null) colors.choose(key);
  }

  function rename(event: Event & { currentTarget: HTMLInputElement }): void {
    void editor.rename(event.currentTarget.value);
  }

  function renameKey(event: KeyboardEvent & { currentTarget: HTMLInputElement }): void {
    if (event.key === "Enter") event.currentTarget.blur();
    if (event.key === "Escape") {
      event.currentTarget.value = editor.name;
      event.currentTarget.blur();
    }
    event.stopPropagation();
  }

  function compare(on: boolean): void {
    editor.compare = on;
  }
</script>

<section class="window scheme-yellow editor" aria-label={editor.name}>
  <header class="window-caption caption">
    <span class="title-row">
      <span class="window-title">{colorsText.colors} -</span>
      <input class="field name" value={editor.name} aria-label={colorsText.paletteName} onchange={rename} onkeydown={renameKey} />
      <span class="made-from">{colorsText.madeFrom(editor.startName)}</span>
    </span>
    <span class="tools">
      <button type="button" class="button" disabled={editor.undoStack.length === 0} onclick={() => editor.undo()}>{text.undo}<kbd>Z</kbd></button>
      <button type="button" class="button" disabled={editor.redoStack.length === 0} onclick={() => editor.redo()}>{colorsText.redo}<kbd>⇧Z</kbd></button>
      <button
        type="button"
        class="button"
        class:on={editor.compare}
        aria-pressed={editor.compare}
        onpointerdown={() => compare(true)}
        onpointerup={() => compare(false)}
        onpointerleave={() => compare(false)}
      >{colorsText.compare}<kbd>C</kbd></button>
      <button
        type="button"
        class="button keep"
        class:on={card?.state === "keep"}
        aria-pressed={card?.state === "keep"}
        disabled={card === null}
        onclick={() => card !== null && void colors.decide(selection, card, "keep")}
      >{colorsText.useInPark}</button>
      <button type="button" class="button" onclick={done}>{text.done}<kbd>Esc</kbd></button>
    </span>
  </header>
  <div class="window-page scheme-grey columns">
    <section class="window list-window">
      <div class="window-caption"><h3 class="window-title">{colorsText.editList}</h3></div>
      <EditList {palettes} {recipe} startDucks={start.allow_ducks} lit={hoveredColor === null ? [] : rampsOf(hoveredColor)} onHover={(ramp) => (hoveredRamp = ramp)} />
    </section>
    <section class="window preview">
      <div class="tabs" role="tablist">
        {#each TABS as tab (tab)}
          <button type="button" class="tab" role="tab" aria-selected={editor.tab === tab} onclick={() => editor.chooseTab(tab)}>{tabNames[tab]}</button>
        {/each}
        <span class="spacer"></span>
        <span class="badge comparing" class:hidden={!editor.compare} aria-hidden={!editor.compare}>{colorsText.comparing}</span>
      </div>
      <div class="window-page preview-page">
        {#if shownPalette !== null}
          {#if editor.tab === "scene"}
            <SampleScene {selection} palettes={shown} palette={shownPalette} full={true} />
          {:else}
            <RideColorTable palette={shownPalette} size="large" ramp={activeRamp} hovered={hoveredColor} onHover={(color) => (hoveredColor = color)} />
          {/if}
        {/if}
      </div>
    </section>
    {#if editPalette !== null}
      <AdjustPanel {palettes} {recipe} palette={editPalette} startDucks={start.allow_ducks} />
    {/if}
  </div>
  <footer class="keys faint">{colorsText.editorKeys}</footer>
</section>

<style>
  .editor {
    flex: 1;
    min-height: 0;
  }

  .caption {
    justify-content: space-between;
    gap: calc(4 * var(--pixel));
    padding: var(--pixel) calc(2 * var(--pixel));
  }

  .title-row,
  .tools {
    display: flex;
    align-items: center;
    gap: calc(3 * var(--pixel));
    min-width: 0;
  }

  .tools {
    flex: none;
    gap: calc(2 * var(--pixel));
  }

  .name {
    width: calc(130 * var(--pixel));
  }

  .made-from {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-family: var(--font-detail);
    color: var(--attention);
    text-shadow: var(--text-outline);
  }

  .columns {
    display: grid;
    grid-template-columns: calc(150 * var(--pixel)) minmax(0, 1fr) calc(186 * var(--pixel));
    gap: calc(4 * var(--pixel));
    padding: calc(4 * var(--pixel));
  }

  .list-window,
  .preview {
    min-height: 0;
  }

  .spacer {
    flex: 1;
  }

  .comparing {
    align-self: center;
    color: var(--attention);
  }

  .comparing.hidden {
    visibility: hidden;
  }

  .preview-page {
    display: flex;
    flex-direction: column;
    gap: calc(5 * var(--pixel));
    padding: calc(5 * var(--pixel));
    overflow-y: auto;
  }

  .keys {
    padding: calc(2 * var(--pixel)) calc(4 * var(--pixel)) 0;
  }
</style>
