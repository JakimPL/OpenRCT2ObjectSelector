<script lang="ts">
  import { app } from "../lib/app.svelte";
  import { text, typeNames } from "../lib/messages";
  import Icon from "./Icon.svelte";

  let progress = $derived.by(() => {
    const summary = app.summary;
    if (summary === null) return { label: "", share: 0 };
    return app.view === "themes"
      ? { label: text.progressThemes(summary.decided_themes, summary.themes), share: summary.decided_themes / Math.max(1, summary.themes) }
      : { label: text.progressSets(summary.decided_sets, summary.sets), share: summary.decided_sets / Math.max(1, summary.sets) };
  });

  /** Object types kept beyond what one park can hold; exports of this selection would stop there. */
  let overLimit = $derived.by(() => {
    const over = (app.summary?.types ?? []).filter((type) => type.kept > type.limit);
    if (over.length === 0) return "";
    return text.overLimits(over.map((type) => text.limitItem(typeNames[type.object_type], type.kept, type.limit)));
  });

  type SaveState = "failed" | "saving" | "saved" | "idle";

  let saveState = $derived<SaveState>(app.failure ? "failed" : app.pending > 0 ? "saving" : app.lastSaved ? "saved" : "idle");
</script>

<footer class="status scheme-green raised">
  <div class="meter"><div style:width="{Math.round(progress.share * 100)}%"></div></div>
  <span class="progress">{progress.label}</span>
  <span class="limits" role="status" title={overLimit}>
    {#if overLimit}<span class="over"><Icon name="warning" /> {overLimit}</span>{/if}
  </span>
  <span class="note" role="status">
    {#if !app.live.connected}
      <span class="lost"><Icon name="warning" />{text.reconnecting}</span>
    {:else if app.note}
      <span class="faint">{text.noteAt(app.note.message, app.note.at)}</span>
    {/if}
  </span>
  <span class="save" role="status">
    <span class="state" class:shown={saveState === "idle"} aria-hidden={saveState !== "idle"}>{text.autosave}</span>
    <span class="state" class:shown={saveState === "saving"} aria-hidden={saveState !== "saving"}><span class="spinner"></span>{text.saving}</span>
    <span class="state" class:shown={saveState === "saved"} aria-hidden={saveState !== "saved"}><Icon name="check" />{text.saved}</span>
    {#if app.failure}
      <span class="state failed shown">
        <Icon name="warning" />{text.saveFailed} {app.failure.message}
        <button type="button" class="link" onclick={() => void app.failure?.retry()}>{text.retry}</button>
      </span>
    {/if}
  </span>
</footer>

<style>
  .status {
    flex: none;
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
    padding: calc(2 * var(--pixel)) calc(4 * var(--pixel));
    min-width: 0;
    white-space: nowrap;
  }

  .status .meter {
    flex: 0 1 280px;
    min-width: 60px;
  }

  .progress,
  .note,
  .limits {
    flex: 0 1 auto;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* Takes the free middle of the bar, so the other slots stay put while a warning comes and goes. */
  .limits {
    flex: 1 1 0;
  }

  .over {
    display: inline-block;
    box-sizing: border-box;
    max-width: 100%;
    vertical-align: middle;
    padding: 0 calc(3 * var(--pixel));
    overflow: hidden;
    text-overflow: ellipsis;
    color: var(--paper);
    background: var(--reject);
  }

  .lost {
    display: inline-flex;
    align-items: center;
    gap: calc(3 * var(--pixel));
    padding: 0 calc(3 * var(--pixel));
    color: var(--paper);
    background: var(--reject);
  }

  .save {
    flex: none;
    display: inline-grid;
    justify-items: end;
    margin-left: auto;
  }

  .state {
    grid-area: 1 / 1;
    display: inline-flex;
    align-items: center;
    gap: calc(3 * var(--pixel));
    white-space: nowrap;
    visibility: hidden;
  }

  .state.shown {
    visibility: visible;
  }

  .state.failed {
    padding: 0 calc(3 * var(--pixel));
    color: var(--paper);
    background: var(--reject);
  }

  .spinner {
    width: calc(4 * var(--pixel));
    height: calc(4 * var(--pixel));
    background: var(--ink);
    animation: blink 600ms steps(2, start) infinite;
  }

  @keyframes blink {
    to {
      visibility: hidden;
    }
  }
</style>
