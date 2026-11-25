<script lang="ts">
  import { onMount } from "svelte";

  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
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

<dialog bind:this={dialog} class="window scheme-grey" aria-labelledby="selections-title" onclose={() => (app.selectionsOpen = false)}>
  <div class="window-caption">
    <h1 id="selections-title" class="window-title">{text.selectionsTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={close}>✕</button>
  </div>
  <div class="tabs scheme-blue" role="tablist">
    {#each TABS as item (item.key)}
      <button type="button" class="tab" role="tab" aria-selected={tab === item.key} onclick={() => (tab = item.key)}>{item.label}</button>
    {/each}
  </div>
  <div class="window-page scheme-blue body" role="tabpanel">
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
    width: min(860px, calc(100vw - 32px));
  }

  .body {
    padding: calc(6 * var(--pixel));
    max-height: 70vh;
    overflow-y: auto;
  }

  .body :global(.stack) {
    display: flex;
    flex-direction: column;
    gap: calc(5 * var(--pixel));
  }

  .body :global(.field-label) {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }

  .body :global(.row) {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(3 * var(--pixel));
  }

  .body :global(.end) {
    justify-content: flex-end;
  }
</style>
