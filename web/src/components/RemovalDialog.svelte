<script lang="ts">
  import { onMount } from "svelte";

  import { ApiError } from "../lib/api";
  import { app, type PendingRemoval } from "../lib/app.svelte";
  import { text } from "../lib/messages";
  import Icon from "./Icon.svelte";

  interface Props {
    pending: PendingRemoval;
  }

  const NAMES_SHOWN = 6;

  let { pending }: Props = $props();
  let dialog: HTMLDialogElement;
  let keep: HTMLButtonElement;
  let busy = $state(false);
  let failure = $state<string | null>(null);

  let names = $derived(pending.plan.objects.slice(0, NAMES_SHOWN).map((item) => item.name));

  /** Opens with "Keep it" focused, so pressing Enter by habit keeps everything. */
  onMount(() => {
    dialog.showModal();
    keep.focus();
  });

  function close(): void {
    if (!busy) dialog.close();
  }

  async function remove(): Promise<void> {
    busy = true;
    failure = null;
    try {
      await app.confirmRemoval();
    } catch (error) {
      failure = error instanceof ApiError || error instanceof Error ? error.message : text.errorPrefix;
      busy = false;
    }
  }
</script>

<dialog
  bind:this={dialog}
  class="window scheme-red"
  aria-labelledby="removal-title"
  aria-describedby="removal-intro"
  onclose={() => (app.removal = null)}
  oncancel={(event) => busy && event.preventDefault()}
>
  <div class="window-caption">
    <h1 id="removal-title" class="window-title">{text.removeTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={close}>✕</button>
  </div>
  <div class="window-page scheme-red body">
    <p id="removal-intro" class="warning"><Icon name="warning" size={16} />{text.removeIntro(pending.plan.objects.length)}</p>
    <p class="names">{text.removeSummary(names, pending.plan.objects.length, pending.plan.files)}</p>
    {#if pending.plan.staying > 0}<p>{text.removeStaying(pending.plan.staying)}</p>{/if}
    <p>{text.removeWhere(pending.plan.quarantine)}</p>
    <p class="faint">{text.removeAgain}</p>
    {#if failure}<p class="failure" role="alert">{failure}</p>{/if}
    <div class="end">
      <button type="button" class="button" bind:this={keep} disabled={busy} onclick={close}>{text.keepIt}</button>
      <button type="button" class="button reject on" disabled={busy} onclick={remove}>{busy ? text.removing : text.remove}</button>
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

  .warning {
    display: flex;
    align-items: center;
    gap: calc(3 * var(--pixel));
  }

  .names {
    overflow-wrap: anywhere;
  }

  .failure {
    padding: calc(2 * var(--pixel)) calc(4 * var(--pixel));
    color: var(--paper);
    background: var(--reject);
  }

  .end {
    display: flex;
    justify-content: flex-end;
    gap: calc(3 * var(--pixel));
  }
</style>
