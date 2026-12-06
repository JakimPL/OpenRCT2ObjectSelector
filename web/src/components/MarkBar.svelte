<script lang="ts">
  import type { Snippet } from "svelte";

  import { text } from "../lib/messages";

  interface Props {
    /** How many cards are shown: loaded and matching the filters. */
    shown: number;
    /** How many of the shown cards are marked. */
    marked: number;
    /** How many marks wait on cards the filters hide or that have not loaded. */
    waiting: number;
    onToggleAll: () => void;
    onClear: () => void;
    /** The buttons acting on every marked card, between the tally and Clear marks. */
    children: Snippet;
  }

  let { shown, marked, waiting, onToggleAll, onClear, children }: Props = $props();

  let allState = $derived<"true" | "mixed" | "false">(shown > 0 && marked === shown ? "true" : marked > 0 ? "mixed" : "false");
  let tally = $derived(
    marked > 0
      ? waiting > 0
        ? `${text.markedCount(marked)} · ${text.markedWaiting(waiting)}`
        : text.markedCount(marked)
      : waiting > 0
        ? text.nothingMarkedWaiting(waiting)
        : text.markHint,
  );
</script>

<div class="bar" role="toolbar" aria-label={text.markedCards}>
  <button type="button" class="chip" role="checkbox" aria-checked={allState} title={text.markAllShownHint} disabled={shown === 0} onclick={onToggleAll}>
    {text.markAllShown}
  </button>
  <span class="tally" class:hint={marked === 0} title={tally}>{tally}</span>
  <span class="actions">
    {@render children()}
    <span class="divider" aria-hidden="true"></span>
    <button type="button" class="button quiet" disabled={marked === 0 && waiting === 0} onclick={onClear}>{text.clearMarks}</button>
  </span>
</div>

<style>
  /* Always on screen, so marking cards never moves the grid below; its buttons wait disabled until a card is marked. */
  .bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(2 * var(--pixel)) calc(4 * var(--pixel));
    margin: 0 calc(4 * var(--pixel)) calc(3 * var(--pixel));
    padding: calc(2 * var(--pixel)) calc(3 * var(--pixel));
    background: var(--shade-mid-light);
    box-shadow: var(--bevel-inset);
  }

  .tally {
    flex: 1 1 200px;
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
  }

  .tally:not(.hint) {
    color: var(--paper);
    text-shadow: var(--text-outline);
  }

  .hint {
    font-family: var(--font-reading);
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(2 * var(--pixel));
  }

  .divider {
    align-self: stretch;
    width: var(--pixel);
    margin: calc(2 * var(--pixel)) calc(2 * var(--pixel));
    background: var(--shade-mid-dark);
    box-shadow: var(--pixel) 0 0 var(--shade-lighter);
  }

  .chip:disabled {
    cursor: default;
    color: var(--shade-mid-dark);
  }
</style>
