<script lang="ts">
  import { app } from "../lib/app.svelte";
  import { text } from "../lib/messages";
  import Icon from "./Icon.svelte";

  const NEW_SELECTION = "new";

  let progress = $derived.by(() => {
    const summary = app.summary;
    if (summary === null) return { label: "", share: 0 };
    return app.view === "themes"
      ? { label: text.progressThemes(summary.decided_themes, summary.themes), share: summary.decided_themes / Math.max(1, summary.themes) }
      : { label: text.progressSets(summary.decided_sets, summary.sets), share: summary.decided_sets / Math.max(1, summary.sets) };
  });

  function pick(event: Event): void {
    const select = event.currentTarget as HTMLSelectElement;
    if (select.value === NEW_SELECTION) {
      const name = window.prompt(text.newSelectionPrompt);
      select.value = String(app.selection);
      if (name?.trim()) void app.createSelection(name.trim());
      return;
    }
    void app.choose(Number(select.value));
  }

  function rename(): void {
    const current = app.selections.find((item) => item.identifier === app.selection);
    const name = window.prompt(text.renamePrompt, current?.name ?? "");
    if (name?.trim()) void app.renameSelection(name.trim());
  }
</script>

<header>
  <div class="brand">
    <span class="logo"><Icon name="logo" size={24} /></span>
    <span class="heading">{text.appName}</span>
  </div>
  <nav class="segmented" aria-label="Views">
    <button type="button" aria-current={app.view === "themes" ? "page" : undefined} onclick={() => app.show("themes")}>{text.themes}</button>
    <button type="button" aria-current={app.view === "objects" ? "page" : undefined} onclick={() => app.show("objects")}>{text.objects}</button>
  </nav>
  <label class="selection muted">
    {text.selection}
    <select class="field" value={String(app.selection)} onchange={pick}>
      {#each app.selections as item (item.identifier)}
        <option value={String(item.identifier)}>{item.name}</option>
      {/each}
      <option value={NEW_SELECTION}>{text.newSelection}</option>
    </select>
  </label>
  <button type="button" class="link" onclick={rename}>{text.rename}</button>
  <div class="progress muted">
    <div class="meter"><div style:width="{Math.round(progress.share * 100)}%"></div></div>
    <span>{progress.label}</span>
  </div>
  <span class="save" class:failed={app.failure !== null} role="status">
    {#if app.failure}
      <Icon name="warning" />{text.saveFailed} {app.failure.message}
      <button type="button" class="link" onclick={() => void app.failure?.retry()}>{text.retry}</button>
    {:else if app.pending > 0}
      <span class="spinner" aria-hidden="true"></span>{text.saving}
    {:else if app.lastSaved}
      <Icon name="check" />{text.saved}
    {:else}
      {text.autosave}
    {/if}
  </span>
  <button type="button" class="button primary" onclick={() => (app.exportOpen = true)}>
    <Icon name="download" />{text.exportLandscape}
  </button>
</header>

<style>
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 16px;
    padding: 10px 20px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 18px;
  }

  .logo {
    color: var(--accent);
    display: flex;
  }

  .selection {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .progress {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: 1 1 260px;
  }

  .save {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--muted);
    font-size: 13px;
    white-space: nowrap;
  }

  .save.failed {
    color: var(--reject-text);
    white-space: normal;
  }

  .spinner {
    width: 12px;
    height: 12px;
    border: 2px solid var(--border);
    border-top-color: var(--accent);
    border-radius: 50%;
    animation: spin 700ms linear infinite;
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }

  .progress .meter {
    flex: 0 1 200px;
    height: 6px;
  }
</style>
