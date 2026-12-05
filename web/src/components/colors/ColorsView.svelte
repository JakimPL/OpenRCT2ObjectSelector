<script lang="ts">
  import { untrack } from "svelte";

  import { app } from "../../lib/app.svelte";
  import { colors, type PaletteFilter } from "../../lib/colors.svelte";
  import { colorsText, sourceLabels, text } from "../../lib/messages";
  import { editor } from "../../lib/palette-editor.svelte";
  import { assets } from "../../lib/palette/assets.svelte";
  import { keepScroll } from "../../lib/scroll";
  import type { Decision } from "../../lib/types";
  import GroupBox from "../GroupBox.svelte";
  import Icon from "../Icon.svelte";
  import Window from "../Window.svelte";
  import { flashOf, type Flash } from "../objects/decisions";
  import PaletteEditor from "./PaletteEditor.svelte";
  import PalettePanel from "./PalettePanel.svelte";
  import PaletteTile from "./PaletteTile.svelte";

  interface Props {
    selection: number;
    /** Whether this view is the one on screen; a hidden view keeps its place and catches up when shown. */
    active: boolean;
  }

  let { selection, active }: Props = $props();
  const FILTERS: PaletteFilter[] = ["all", "built_in", "custom", "yours"];
  const FLASH_DURATION = 450;
  const KEYS: Record<string, Decision> = { k: "keep", r: "reject", l: "undecided" };

  let loaded = "";
  let flashes = $state<Record<string, Flash>>({});
  let search = $state("");

  let shownCards = $derived(
    colors.cards.filter(
      (card) =>
        (colors.filter === "all" || card.source === colors.filter) &&
        card.name.toLowerCase().includes(search.trim().toLowerCase()),
    ),
  );
  let open = $derived(colors.open ?? null);
  let editing = $derived(
    editor.key !== null && editor.recipe !== null && editor.palettes !== null && editor.start !== null && editor.shown !== null,
  );

  $effect(() => {
    if (active) void assets.load();
  });

  $effect(() => {
    const signature = `${selection}|${app.revision}`;
    if (!active || signature === loaded) return;
    loaded = signature;
    untrack(() => void app.guard(() => colors.load(selection)));
  });

  $effect(() => {
    const revealed = app.revealed;
    if (revealed === null || !active || revealed.listing !== "water") return;
    untrack(() => {
      colors.choose(revealed.key);
      app.revealed = null;
    });
  });

  $effect(() => {
    if (colors.openKey === null && colors.cards.length > 0) untrack(() => colors.choose(colors.kept[0]?.key ?? colors.cards[0]?.key ?? null));
  });

  function count(filter: PaletteFilter): number {
    return filter === "all" ? colors.cards.length : colors.cards.filter((card) => card.source === filter).length;
  }

  async function decide(decision: Decision): Promise<void> {
    const card = colors.open;
    if (card === null) return;
    const next = card.own === decision ? null : decision;
    flashes = { ...flashes, [card.key]: flashOf(next) };
    setTimeout(() => {
      const { [card.key]: _, ...rest } = flashes;
      flashes = rest;
    }, FLASH_DURATION);
    await colors.decide(selection, card, decision);
  }

  function typing(event: KeyboardEvent): boolean {
    const target = event.target as HTMLElement;
    const field = target instanceof HTMLInputElement && target.type !== "range" && target.type !== "checkbox";
    return field || ["SELECT", "TEXTAREA"].includes(target.tagName);
  }

  function editorKey(event: KeyboardEvent): void {
    const key = event.key.toLowerCase();
    if (key === "c" && !event.repeat) editor.compare = true;
    else if (key === "z" && event.shiftKey) editor.redo();
    else if (key === "z") editor.undo();
    else if (event.key === "Escape") {
      const opened = editor.key;
      editor.close();
      if (opened !== null) colors.choose(opened);
    } else return;
    event.preventDefault();
  }

  function onKey(event: KeyboardEvent): void {
    if (!active || app.dialogOpen || typing(event) || event.ctrlKey || event.metaKey || event.altKey) return;
    if (editing) {
      editorKey(event);
      return;
    }
    const key = event.key.toLowerCase();
    const decision = KEYS[key];
    if (decision !== undefined) {
      event.preventDefault();
      void decide(decision);
    } else if (key === "z") {
      event.preventDefault();
      void app.undoLast();
    }
  }

  function onKeyUp(event: KeyboardEvent): void {
    if (event.key.toLowerCase() === "c") editor.compare = false;
  }
</script>

<svelte:window onkeydown={onKey} onkeyup={onKeyUp} onblur={() => (editor.compare = false)} />

<div class="layout">
  {#if editing && editor.recipe !== null && editor.palettes !== null && editor.start !== null && editor.shown !== null}
    <PaletteEditor {selection} palettes={editor.palettes} shown={editor.shown} start={editor.start} recipe={editor.recipe} />
  {:else}
    <Window title={colorsText.colors} frame="yellow" page="grey" size="fill">
      <div class="content">
        <aside class="sidebar" aria-label={colorsText.colors}>
          <p class="faint intro">{colorsText.intro}</p>
          <GroupBox title={text.source}>
            <div class="list">
              {#each FILTERS as filter (filter)}
                <button type="button" class="filter" aria-pressed={colors.filter === filter} onclick={() => colors.setFilter(filter)}>
                  {sourceLabels[filter]}<span class="count">{count(filter)}</span>
                </button>
              {/each}
            </div>
          </GroupBox>
          <button type="button" class="button" onclick={() => void colors.create()}>{colorsText.newPalette}</button>
          <GroupBox title={colorsText.inPark}>
            <span class="lines" class:faint={colors.kept.length === 0} style:--lines={2}>
              {colors.kept.length === 0 ? colorsText.noneInPark : colors.kept.map((card) => card.name).join(", ")}
            </span>
            <span class="faint lines" style:--lines={4}>{colors.kept.length > 1 ? colorsText.severalKept(colors.kept.length) : colorsText.switchHint}</span>
          </GroupBox>
          <span class="faint">{colorsText.keysHint}</span>
        </aside>
        <main>
          <div class="toolbar">
            <label class="search">
              <Icon name="search" size={16} />
              <span class="visually-hidden">{colorsText.searchPalettes}</span>
              <input type="search" placeholder={colorsText.searchPalettes} bind:value={search} />
            </label>
            <span>{colorsText.paletteCount(shownCards.length)}</span>
          </div>
          <div class="scroller" use:keepScroll={active}>
            <div class="grid">
              {#each shownCards as card (card.key)}
                <PaletteTile {card} open={card.key === colors.openKey} flash={flashes[card.key] ?? null} onOpen={() => colors.choose(card.key)} />
              {/each}
            </div>
            {#if colors.loaded && shownCards.length === 0}<p class="empty">{colorsText.pickPalette}</p>{/if}
          </div>
        </main>
      </div>
    </Window>
    {#if open !== null}
      <PalettePanel {selection} card={open} />
    {:else}
      <Window title={colorsText.colors} frame="yellow" page="grey" size="side">
        <p class="panel">{colors.loaded ? colorsText.pickPalette : text.loading}</p>
      </Window>
    {/if}
  {/if}
</div>

<style>
  .layout {
    flex: 1;
    min-height: 0;
    display: flex;
    gap: calc(3 * var(--pixel));
  }

  .content {
    flex: 1;
    min-height: 0;
    display: flex;
  }

  .intro {
    margin: 0;
  }

  main {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    padding: 0 calc(4 * var(--pixel)) calc(4 * var(--pixel)) 0;
  }

  .scroller {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    background: var(--shade-mid-light);
    box-shadow: var(--bevel-inset);
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(196px, 1fr));
    gap: calc(4 * var(--pixel));
    padding: calc(4 * var(--pixel));
  }
</style>
