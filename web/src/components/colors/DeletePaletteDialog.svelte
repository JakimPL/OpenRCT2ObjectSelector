<script lang="ts">
  import { onMount } from "svelte";

  import { app, type PendingPaletteDeletion } from "../../lib/app.svelte";
  import { colors } from "../../lib/colors.svelte";
  import { colorsText, text } from "../../lib/messages";

  interface Props {
    pending: PendingPaletteDeletion;
  }

  let { pending }: Props = $props();
  let dialog: HTMLDialogElement;
  let keep: HTMLButtonElement;
  let busy = $state(false);

  /** Opens with "Keep it" focused, so pressing Enter by habit keeps the palette. */
  onMount(() => {
    dialog.showModal();
    keep.focus();
  });

  function close(): void {
    if (!busy) dialog.close();
  }

  async function remove(): Promise<void> {
    busy = true;
    await colors.remove(pending.key);
    busy = false;
    dialog.close();
  }
</script>

<dialog
  bind:this={dialog}
  class="window scheme-red"
  aria-labelledby="palette-deletion-title"
  aria-describedby="palette-deletion-text"
  onclose={() => (app.paletteDeletion = null)}
  oncancel={(event) => busy && event.preventDefault()}
>
  <div class="window-caption">
    <h1 id="palette-deletion-title" class="window-title">{colorsText.deleteTitle(pending.name)}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={close}>✕</button>
  </div>
  <div class="window-page scheme-red body">
    <p id="palette-deletion-text">{colorsText.deleteConfirm(pending.name)}</p>
    <div class="end">
      <button type="button" class="button" bind:this={keep} disabled={busy} onclick={close}>{text.keepIt}</button>
      <button type="button" class="button reject on" disabled={busy} onclick={() => void remove()}>{text.yesDelete}</button>
    </div>
  </div>
</dialog>

<style>
  dialog {
    width: min(480px, calc(100vw - 32px));
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: calc(5 * var(--pixel));
    padding: calc(6 * var(--pixel));
  }

  p {
    margin: 0;
  }

  .end {
    display: flex;
    justify-content: flex-end;
    gap: calc(2 * var(--pixel));
  }
</style>
