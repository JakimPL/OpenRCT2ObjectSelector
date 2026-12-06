<script lang="ts">
  import { onMount } from "svelte";

  import { api } from "../lib/api";
  import { app } from "../lib/app.svelte";
  import { colorsText, text } from "../lib/messages";
  import type { ExportResult } from "../lib/types";

  interface Props {
    result: ExportResult;
  }

  let { result }: Props = $props();
  const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]"]);
  const local = LOCAL_HOSTS.has(window.location.hostname);
  let dialog: HTMLDialogElement;
  let ok: HTMLButtonElement;
  let failure = $state<string | null>(null);

  onMount(() => {
    dialog.showModal();
    ok.focus();
  });

  async function reveal(): Promise<void> {
    try {
      await api.revealPark(result.park);
      failure = null;
    } catch (error) {
      failure = error instanceof Error ? error.message : text.errorPrefix;
    }
  }
</script>

<dialog bind:this={dialog} class="window scheme-green" aria-labelledby="exported-title" onclose={() => (app.exported = null)}>
  <div class="window-caption">
    <h1 id="exported-title" class="window-title">{text.exportedTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={() => dialog.close()}>✕</button>
  </div>
  <div class="window-page body">
    <p>{text.exportedText}</p>
    <p class="path inset">{result.path}</p>
    {#if result.tabs.length > 0}<p class="notice">{text.tabsWritten(result.tabs)}</p>{/if}
    {#if result.palettes.length > 0}<p class="notice">{colorsText.palettesWritten(result.palettes)}</p>{/if}
    <p class="faint lines" style:--lines={2} role="status">{failure ?? (local ? "" : text.showInFolderElsewhere)}</p>
    <div class="end">
      <button type="button" class="button" disabled={!local} onclick={() => void reveal()}>{text.showInFolder}</button>
      <button type="button" class="button primary" bind:this={ok} onclick={() => dialog.close()}>{text.ok}</button>
    </div>
  </div>
</dialog>

<style>
  dialog {
    width: min(560px, calc(100vw - 32px));
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: calc(4 * var(--pixel));
    padding: calc(6 * var(--pixel));
  }

  p {
    margin: 0;
  }

  .path {
    padding: calc(3 * var(--pixel)) calc(4 * var(--pixel));
    font-family: var(--font-detail);
    overflow-wrap: anywhere;
    user-select: all;
  }

  .end {
    display: flex;
    justify-content: flex-end;
    gap: calc(3 * var(--pixel));
  }
</style>
