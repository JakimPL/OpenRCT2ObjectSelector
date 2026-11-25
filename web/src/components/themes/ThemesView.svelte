<script lang="ts">
  import { api } from "../../lib/api";
  import { app, recall, remember } from "../../lib/app.svelte";
  import { sourceLabels, statusLabels, text, typeNames } from "../../lib/messages";
  import { PagedList } from "../../lib/paged.svelte";
  import type { ThemeDecision, ObjectType, SourceFilter, StatusFilter, ThemeCard, ThemeQuery, ThemeSort } from "../../lib/types";
  import { visible } from "../../lib/visible";
  import Icon from "../Icon.svelte";
  import { flashOf, themeMessage, type Flash } from "../objects/decisions";
  import ThemePanel from "./ThemePanel.svelte";
  import ThemeTile from "./ThemeTile.svelte";

  interface Props {
    selection: number;
  }

  let { selection }: Props = $props();

  const SOURCES: SourceFilter[] = ["all", "built_in", "custom"];
  const STATUSES: StatusFilter[] = ["all", "undecided", "kept", "partly", "rejected"];
  const CONTENTS: ObjectType[] = ["scenery_small", "scenery_large", "scenery_wall", "footpath_item", "footpath_banner"];
  const SORTS: ThemeSort[] = ["name", "size"];
  const SEARCH_DELAY = 250;

  const DEFAULT_QUERY: ThemeQuery = { text: "", source: "all", status: "all", contains: null, sort: "name" };
  const FLASH_DURATION = 450;

  const initialQuery = recall("themes-query", DEFAULT_QUERY);
  let query = $state<ThemeQuery>(initialQuery);
  let search = $state(initialQuery.text);
  let openKey = $state<string | null>(recall("open-theme", { key: null as string | null }).key);
  let flashes = $state<Record<string, Flash>>({});
  const themes = new PagedList<ThemeCard>((offset, limit) => api.themes(selection, query, offset, limit));
  let lastSignature = "";

  $effect(() => {
    const value = search;
    const timer = setTimeout(() => {
      if (value.trim() !== query.text) query = { ...query, text: value.trim() };
    }, SEARCH_DELAY);
    return () => clearTimeout(timer);
  });

  $effect(() => {
    remember("themes-query", query);
  });

  $effect(() => {
    remember("open-theme", { key: openKey });
  });

  $effect(() => {
    const signature = `${selection}|${JSON.stringify(query)}`;
    void app.revision;
    const sameView = signature === lastSignature;
    lastSignature = signature;
    void app.guard(() => themes.reload(sameView));
  });

  $effect(() => {
    if (openKey === null && themes.items[0]) openKey = themes.items[0].key;
  });

  function flash(key: string, kind: Flash): void {
    flashes = { ...flashes, [key]: kind };
    setTimeout(() => {
      const { [key]: _, ...rest } = flashes;
      flashes = rest;
    }, FLASH_DURATION);
  }

  /** Shows a theme decision at once, then saves it; clicking the active choice clears it. */
  async function decide(theme: ThemeCard, decision: ThemeDecision): Promise<void> {
    const next = theme.decision === decision ? null : decision;
    themes.patch(theme.key, { decision: next });
    flash(theme.key, flashOf(next));
    const saved = await app.save(async () => {
      const result = await api.decideTheme(selection, theme.key, next);
      app.notify(themeMessage(theme.name, next), async () => {
        await api.decideTheme(selection, theme.key, result.previous);
      });
    });
    if (!saved) themes.patch(theme.key, theme);
    app.changed();
  }

  function onKey(event: KeyboardEvent): void {
    const target = event.target as HTMLElement;
    if (["INPUT", "SELECT", "TEXTAREA"].includes(target.tagName) || app.exportOpen || app.selectionsOpen) return;
    if (event.key.toLowerCase() === "z" && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      void app.undoLast();
    }
  }
</script>

<svelte:window onkeydown={onKey} />

<div class="layout">
  <aside class="sidebar" aria-label="Filters">
    <div class="sidebar-group">
      <span class="label">{text.source}</span>
      {#each SOURCES as source (source)}
        <button type="button" class="filter" aria-pressed={query.source === source} onclick={() => (query = { ...query, source })}>
          {sourceLabels[source]}
        </button>
      {/each}
    </div>
    <div class="sidebar-group">
      <span class="label">{text.decision}</span>
      {#each STATUSES as status (status)}
        <button type="button" class="filter" aria-pressed={query.status === status} onclick={() => (query = { ...query, status })}>
          {statusLabels[status]}
        </button>
      {/each}
    </div>
    <div class="sidebar-group">
      <span class="label">{text.contains}</span>
      <button type="button" class="filter" aria-pressed={query.contains === null} onclick={() => (query = { ...query, contains: null })}>
        {statusLabels.all}
      </button>
      {#each CONTENTS as contains (contains)}
        <button type="button" class="filter" aria-pressed={query.contains === contains} onclick={() => (query = { ...query, contains })}>
          {typeNames[contains]}
        </button>
      {/each}
    </div>
  </aside>

  <main>
    <div class="toolbar">
      <label class="search">
        <Icon name="search" size={16} />
        <span class="visually-hidden">{text.searchThemes}</span>
        <input type="search" placeholder={text.searchThemes} bind:value={search} />
      </label>
      <span class="muted">{text.themeCount(themes.total)}</span>
      <label class="sort muted">
        {text.sort}
        <select class="field" value={query.sort} onchange={(event) => (query = { ...query, sort: event.currentTarget.value as ThemeSort })}>
          {#each SORTS as sort (sort)}
            <option value={sort}>{text.sortNames[sort]}</option>
          {/each}
        </select>
      </label>
    </div>
    <div class="grid">
      {#each themes.items as theme (theme.key)}
        <ThemeTile {theme} flash={flashes[theme.key] ?? null} open={theme.key === openKey} onOpen={() => (openKey = theme.key)} onDecide={(decision) => decide(theme, decision)} />
      {/each}
    </div>
    {#if !themes.loading && themes.items.length === 0}
      <p class="empty">{text.nothingFound}</p>
    {/if}
    {#if !themes.complete}
      <div class="more" use:visible={() => void themes.more()}>{text.loading}</div>
    {/if}
  </main>

  {#if openKey !== null}
    <ThemePanel {selection} themeKey={openKey} />
  {:else}
    <aside class="panel"><p class="muted">{text.pickTheme}</p></aside>
  {/if}
</div>

<style>
  .layout {
    flex: 1;
    min-height: 0;
    display: flex;
  }

  main {
    flex: 1;
    min-width: 0;
    overflow-y: auto;
  }

  .sort {
    margin-left: auto;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
    gap: 14px;
    padding: 16px 20px 28px;
  }

  .more {
    padding: 20px;
    color: var(--faint);
    text-align: center;
  }
</style>
