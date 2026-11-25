<script lang="ts">
  import { onMount } from "svelte";

  import { api } from "../lib/api";
  import { app } from "../lib/app.svelte";
  import { text, typeNames } from "../lib/messages";
  import Icon from "./Icon.svelte";

  interface Props {
    selection: number;
  }

  let { selection }: Props = $props();
  let dialog: HTMLDialogElement;
  let templates = $state<string[]>([]);
  let template = $state("");
  let overwrite = $state(false);
  let busy = $state(false);
  let result = $state<string | null>(null);
  let failure = $state<string | null>(null);
  let name = $state(app.selections.find((item) => item.identifier === app.selection)?.name ?? text.defaultParkName);

  let rows = $derived((app.summary?.types ?? []).filter((item) => item.kept > 0 || item.object_type === "scenery_group"));
  let over = $derived(rows.filter((item) => item.kept > item.limit));

  onMount(() => {
    dialog.showModal();
    void app.guard(async () => {
      templates = await api.templates();
      template = templates.find((item) => item.toLowerCase() === "empty.park") ?? templates[0] ?? "";
    });
  });

  function close(): void {
    dialog.close();
    app.exportOpen = false;
  }

  async function exportPark(): Promise<void> {
    busy = true;
    failure = null;
    result = null;
    try {
      const report = await api.exportPark(selection, name, template, overwrite);
      result = text.exported(report.path, report.added);
    } catch (error) {
      failure = error instanceof Error ? error.message : text.errorPrefix;
    } finally {
      busy = false;
    }
  }
</script>

<dialog bind:this={dialog} class="window scheme-green" aria-labelledby="export-title" onclose={() => (app.exportOpen = false)}>
  <div class="window-caption">
    <h1 id="export-title" class="window-title">{text.exportTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={close}>✕</button>
  </div>
  <div class="window-page body">
    <div class="fields">
      <label>{text.landscapeName}<input class="field" type="text" bind:value={name} /></label>
      <label>
        {text.startFrom}
        <select class="field" bind:value={template}>
          {#each templates as item (item)}<option value={item}>{item}</option>{/each}
        </select>
      </label>
    </div>
    {#if templates.length === 0}<p class="notice bad">{text.noTemplates}</p>{/if}
    <div class="table">
      <span class="head">{text.objectType}</span><span class="head">{text.keptColumn}</span><span class="head">{text.roomColumn}</span>
      {#each rows as row (row.object_type)}
        <span class:bad={row.kept > row.limit}>{typeNames[row.object_type]}</span>
        <span class="number" class:bad={row.kept > row.limit}>{row.kept.toLocaleString("en-US")}</span>
        <span class="room">
          <span class="meter" class:over={row.kept > row.limit}><span style:width="{Math.min(100, (row.kept / row.limit) * 100)}%"></span></span>
          <span class="limit">{text.ofLimit(row.limit)}</span>
        </span>
      {/each}
    </div>
    {#each over as row (row.object_type)}
      <p class="notice bad" role="alert"><Icon name="warning" />{text.overLimit(typeNames[row.object_type], row.limit, row.kept - row.limit)}</p>
    {/each}
    <label class="check"><input type="checkbox" bind:checked={overwrite} />{text.replaceExisting}</label>
    {#if result}<p class="notice" role="status">{result}</p>{/if}
    {#if failure}<p class="notice bad" role="alert">{failure}</p>{/if}
    <div class="foot">
      <button type="button" class="button" onclick={close}>{text.cancel}</button>
      <button type="button" class="button primary" disabled={busy || over.length > 0 || !template || !name.trim()} onclick={exportPark}>
        <Icon name="download" />{busy ? text.exporting : text.exportLandscape}
      </button>
    </div>
  </div>
</dialog>

<style>
  dialog {
    width: min(820px, calc(100vw - 32px));
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: calc(5 * var(--pixel));
    padding: calc(6 * var(--pixel));
    max-height: 80vh;
    overflow-y: auto;
  }

  .fields {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: calc(6 * var(--pixel));
  }

  .fields label {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }

  .table {
    display: grid;
    grid-template-columns: 1.4fr 0.6fr 2fr;
    gap: calc(1 * var(--pixel)) calc(6 * var(--pixel));
    align-items: center;
    padding: calc(3 * var(--pixel)) calc(4 * var(--pixel));
    background: var(--shade-mid-light);
    box-shadow: var(--bevel-inset);
  }

  .head {
    color: var(--shade-bright);
  }

  .number {
    font-variant-numeric: tabular-nums;
  }

  .room {
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .room .meter {
    flex: 1;
    display: block;
  }

  .room .meter span {
    display: block;
    height: 100%;
    background: var(--keep);
    box-shadow:
      inset calc(-1 * var(--pixel)) calc(-1 * var(--pixel)) 0 var(--keep-edge-dark),
      inset var(--pixel) var(--pixel) 0 var(--keep-edge-light);
  }

  .room .meter.over span {
    background: var(--reject);
    box-shadow:
      inset calc(-1 * var(--pixel)) calc(-1 * var(--pixel)) 0 var(--reject-edge-dark),
      inset var(--pixel) var(--pixel) 0 var(--reject-edge-light);
  }

  .limit {
    flex: 0 0 5.5em;
    font-family: var(--font-detail);
  }

  .bad {
    padding: 0 calc(2 * var(--pixel));
    color: var(--paper);
    background: var(--reject);
  }

  .check {
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
    cursor: pointer;
  }

  .foot {
    display: flex;
    justify-content: flex-end;
    gap: calc(3 * var(--pixel));
  }
</style>
