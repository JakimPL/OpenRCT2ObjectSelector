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

<dialog bind:this={dialog} aria-labelledby="export-title" onclose={() => (app.exportOpen = false)}>
  <div class="head">
    <h1 id="export-title" class="heading">{text.exportTitle}</h1>
    <button type="button" class="button quiet close" aria-label={text.close} onclick={close}><Icon name="close" size={18} /></button>
  </div>
  <div class="body">
    <div class="fields">
      <label>{text.landscapeName}<input class="field" type="text" bind:value={name} /></label>
      <label>
        {text.startFrom}
        <select class="field" bind:value={template}>
          {#each templates as item (item)}<option value={item}>{item}</option>{/each}
        </select>
      </label>
    </div>
    {#if templates.length === 0}<p class="warning">{text.noTemplates}</p>{/if}
    <div class="table">
      <span class="label">{text.objectType}</span><span class="label">{text.keptColumn}</span><span class="label">{text.roomColumn}</span>
      {#each rows as row (row.object_type)}
        <span class:bad={row.kept > row.limit}>{typeNames[row.object_type]}</span>
        <span class="number" class:bad={row.kept > row.limit}>{row.kept.toLocaleString("en-US")}</span>
        <span class="room">
          <span class="meter" class:over={row.kept > row.limit}><span style:width="{Math.min(100, (row.kept / row.limit) * 100)}%"></span></span>
          <span class="faint">of {row.limit.toLocaleString("en-US")}</span>
        </span>
      {/each}
    </div>
    {#each over as row (row.object_type)}
      <p class="warning" role="alert"><Icon name="warning" />{text.overLimit(typeNames[row.object_type], row.limit, row.kept - row.limit)}</p>
    {/each}
    <label class="check"><input type="checkbox" bind:checked={overwrite} />{text.replaceExisting}</label>
    {#if result}<p class="success" role="status">{result}</p>{/if}
    {#if failure}<p class="warning" role="alert">{failure}</p>{/if}
  </div>
  <div class="foot">
    <button type="button" class="button quiet" onclick={close}>{text.cancel}</button>
    <button type="button" class="button primary" disabled={busy || over.length > 0 || !template || !name.trim()} onclick={exportPark}>
      <Icon name="download" />{busy ? text.exporting : text.exportLandscape}
    </button>
  </div>
</dialog>

<style>
  dialog {
    width: min(760px, calc(100vw - 32px));
    padding: 0;
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 14px;
  }

  dialog::backdrop {
    background: rgba(8, 9, 12, 0.7);
  }

  .head,
  .foot {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 16px 24px;
  }

  .head {
    justify-content: space-between;
    border-bottom: 1px solid var(--border);
  }

  .foot {
    justify-content: flex-end;
    border-top: 1px solid var(--border);
  }

  h1 {
    margin: 0;
    font-size: 22px;
  }

  .close {
    border: 0;
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: 16px;
    padding: 20px 24px;
    max-height: 70vh;
    overflow-y: auto;
  }

  .fields {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
  }

  .fields label {
    display: flex;
    flex-direction: column;
    gap: 6px;
    color: var(--muted);
  }

  .table {
    display: grid;
    grid-template-columns: 1.4fr 0.6fr 2fr;
    gap: 10px 12px;
    align-items: center;
  }

  .number {
    font-variant-numeric: tabular-nums;
  }

  .room {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .room .meter {
    flex: 1;
    display: block;
  }

  .room .meter span {
    display: block;
    height: 100%;
    background: var(--accent);
  }

  .room .meter.over span {
    background: #e0705f;
  }

  .bad {
    color: var(--reject-text);
    font-weight: 600;
  }

  .warning,
  .success {
    display: flex;
    gap: 8px;
    align-items: center;
    margin: 0;
    padding: 12px 14px;
    border-radius: 10px;
    line-height: 1.45;
  }

  .warning {
    background: #2a1f1d;
    border: 1px solid #5a3530;
    color: #f6d0ca;
  }

  .success {
    background: #1f2a26;
    border: 1px solid var(--keep);
    color: var(--keep-text);
  }

  .check {
    display: flex;
    align-items: center;
    gap: 10px;
    color: var(--text-soft);
  }

  .check input {
    width: 18px;
    height: 18px;
    accent-color: var(--accent);
  }
</style>
