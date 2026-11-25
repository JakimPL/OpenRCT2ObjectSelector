<script lang="ts">
  import { onMount } from "svelte";

  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import Icon from "../Icon.svelte";
  import CombineTab from "./CombineTab.svelte";
  import ImportTab from "./ImportTab.svelte";
  import YourSelectionsTab from "./YourSelectionsTab.svelte";

  type Tab = "yours" | "import" | "combine";

  const TABS: { key: Tab; label: string }[] = [
    { key: "yours", label: text.tabYours },
    { key: "import", label: text.tabImport },
    { key: "combine", label: text.tabCombine },
  ];

  let dialog: HTMLDialogElement;
  let tab = $state<Tab>("yours");

  onMount(() => dialog.showModal());

  function close(): void {
    dialog.close();
  }
</script>

<dialog bind:this={dialog} aria-labelledby="selections-title" onclose={() => (app.selectionsOpen = false)}>
  <div class="head">
    <h1 id="selections-title" class="heading">{text.selectionsTitle}</h1>
    <button type="button" class="button quiet close" aria-label={text.close} onclick={close}><Icon name="close" size={18} /></button>
  </div>
  <div class="tabs" role="tablist">
    {#each TABS as item (item.key)}
      <button type="button" role="tab" aria-selected={tab === item.key} onclick={() => (tab = item.key)}>{item.label}</button>
    {/each}
  </div>
  <div class="body" role="tabpanel">
    {#if tab === "yours"}
      <YourSelectionsTab onDone={close} />
    {:else if tab === "import"}
      <ImportTab onDone={close} />
    {:else}
      <CombineTab onDone={close} />
    {/if}
  </div>
</dialog>

<style>
  dialog {
    width: min(780px, calc(100vw - 32px));
    padding: 0;
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 14px;
  }

  dialog::backdrop {
    background: rgba(8, 9, 12, 0.7);
  }

  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 24px;
    border-bottom: 1px solid var(--border);
  }

  h1 {
    margin: 0;
    font-size: 22px;
  }

  .close {
    border: 0;
  }

  .tabs {
    display: flex;
    gap: 4px;
    padding: 10px 24px 0;
    border-bottom: 1px solid var(--border);
  }

  .tabs button {
    padding: 10px 14px;
    border: 0;
    border-bottom: 2px solid transparent;
    background: transparent;
    color: var(--muted);
    transition: color 120ms ease, border-color 120ms ease;
  }

  .tabs button:hover {
    color: var(--text);
  }

  .tabs button[aria-selected="true"] {
    border-bottom-color: var(--accent);
    color: var(--text);
    font-weight: 600;
  }

  .body {
    padding: 20px 24px 24px;
    max-height: 70vh;
    overflow-y: auto;
  }

  .body :global(.stack) {
    display: flex;
    flex-direction: column;
    gap: 14px;
  }

  .body :global(.field-label) {
    display: flex;
    flex-direction: column;
    gap: 6px;
    color: var(--muted);
  }

  .body :global(.notice) {
    margin: 0;
    padding: 12px 14px;
    border-radius: 10px;
    line-height: 1.45;
    background: #1f2a26;
    border: 1px solid var(--keep);
    color: var(--keep-text);
  }

  .body :global(.notice.bad) {
    background: #2a1f1d;
    border-color: #5a3530;
    color: #f6d0ca;
  }

  .body :global(.row) {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
  }

  .body :global(.end) {
    justify-content: flex-end;
  }
</style>
