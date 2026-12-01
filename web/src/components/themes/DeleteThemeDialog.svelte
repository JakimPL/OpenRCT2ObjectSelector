<script lang="ts">
  import { onMount } from "svelte";

  import { app, type PendingThemeDeletion } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import { tray } from "../../lib/theme-tray.svelte";

  interface Props {
    pending: PendingThemeDeletion;
  }

  let { pending }: Props = $props();
  let dialog: HTMLDialogElement;
  let keep: HTMLButtonElement;
  let busy = $state(false);

  /** Opens with "Keep it" focused, so pressing Enter by habit keeps the theme. */
  onMount(() => {
    dialog.showModal();
    keep.focus();
  });

  function close(): void {
    if (!busy) dialog.close();
  }

  async function remove(): Promise<void> {
    busy = true;
    await tray.deleteTheme(pending.key);
    busy = false;
    dialog.close();
  }
</script>

<dialog
  bind:this={dialog}
  class="window scheme-red"
  aria-labelledby="theme-deletion-title"
  aria-describedby="theme-deletion-text"
  onclose={() => (app.themeDeletion = null)}
  oncancel={(event) => busy && event.preventDefault()}
>
  <div class="window-caption">
    <h1 id="theme-deletion-title" class="window-title">{text.deleteThemeTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={close}>✕</button>
  </div>
  <div class="window-page scheme-red body">
    <p id="theme-deletion-text">{text.deleteThemeConfirm(pending.name)}</p>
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
