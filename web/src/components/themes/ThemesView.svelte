<script lang="ts">
  import { untrack } from "svelte";

  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { recall, remember } from "../../lib/storage";
  import { sourceLabels, statusLabels, text, typeNames } from "../../lib/messages";
  import { PagedList } from "../../lib/paged.svelte";
  import { tray } from "../../lib/theme-tray.svelte";
  import type { ThemeDecision, ObjectType, SourceFilter, StatusFilter, ThemeCard, ThemeQuery, ThemeSort } from "../../lib/types";
  import { keepScroll } from "../../lib/scroll";
  import { visible } from "../../lib/visible";
  import GroupBox from "../GroupBox.svelte";
  import Icon from "../Icon.svelte";
  import Window from "../Window.svelte";
  import ContextMenu from "../ContextMenu.svelte";
  import { flashOf, themeMessage, type Flash } from "../objects/decisions";
  import { menuAt, themeDecisionEntries, themeRemovalEntries, yourThemeEntries, type OpenMenu } from "../objects/menus";
  import ThemePanel from "./ThemePanel.svelte";
  import ThemeTile from "./ThemeTile.svelte";

  interface Props {
    selection: number;
    /** Whether this view is the one on screen; a hidden view keeps its place and catches up when shown. */
    active: boolean;
  }

  let { selection, active }: Props = $props();

  const SOURCES: SourceFilter[] = ["all", "built_in", "custom", "yours"];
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
  let menu = $state<OpenMenu | null>(null);
  const themes = new PagedList<ThemeCard>((offset, limit) => api.themes(selection, query, offset, limit));
  let lastSignature = "";
  let loadedRevision = -1;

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
    const revision = app.revision;
    if (!active) return;
    const sameView = signature === lastSignature;
    if (sameView && revision === loadedRevision) return;
    lastSignature = signature;
    loadedRevision = revision;
    // Reloading reads the list it replaces; untracked, so the new list does not start another reload.
    untrack(() => void app.guard(() => themes.reload(sameView)));
  });

  $effect(() => {
    if (openKey !== null) return;
    const first = themes.items.find((item) => !app.removed.has(item.key));
    if (first) openKey = first.key;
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
      app.notify(themeMessage(theme.name, next), () =>
        api.restoreTheme(selection, theme.key, { restore: result.previous, expected: next }),
      );
    });
    if (!saved) themes.patch(theme.key, theme);
    app.changed();
  }

  function openMenu(event: MouseEvent, theme: ThemeCard): void {
    const decisions = themeDecisionEntries(theme, (decision) => void decide(theme, decision));
    const yours = theme.editable
      ? yourThemeEntries(
          () => edit(theme.key),
          () => (app.themeDeletion = { key: theme.key, name: theme.name }),
        )
      : themeRemovalEntries(theme);
    menu = menuAt(event, theme.name, [...decisions, ...yours]);
  }

  function closeMenu(): void {
    const trigger = menu?.trigger;
    menu = null;
    trigger?.focus();
  }

  $effect(() => {
    if (openKey !== null && app.removed.has(openKey)) openKey = null;
  });

  /** Opens a theme of yours in the tray on the Objects view, where its objects are picked. */
  function edit(key: string): void {
    tray.open(key);
    app.show("objects");
  }

  async function adopt(theme: ThemeCard): Promise<void> {
    const adopted = await tray.adopt(selection, theme.key, theme.name);
    if (adopted !== null) openKey = adopted;
  }

  async function startTheme(): Promise<void> {
    await tray.start(selection, []);
    app.show("objects");
  }

  function onKey(event: KeyboardEvent): void {
    const target = event.target as HTMLElement;
    if (!active || ["INPUT", "SELECT", "TEXTAREA"].includes(target.tagName) || app.dialogOpen) return;
    if (event.key.toLowerCase() === "z" && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      void app.undoLast();
    }
  }
</script>

<svelte:window onkeydown={onKey} />

<div class="layout">
  <Window title={text.themes} frame="brown" page="green" size="fill">
    <div class="content">
      <aside class="sidebar" aria-label={text.filters}>
        <GroupBox title={text.source}>
          <div class="list">
            {#each SOURCES as source (source)}
              <button type="button" class="filter" aria-pressed={query.source === source} onclick={() => (query = { ...query, source })}>
                {sourceLabels[source]}
              </button>
            {/each}
          </div>
        </GroupBox>
        <GroupBox title={text.decision}>
          <div class="list">
            {#each STATUSES as status (status)}
              <button type="button" class="filter" aria-pressed={query.status === status} onclick={() => (query = { ...query, status })}>
                {statusLabels[status]}
              </button>
            {/each}
          </div>
        </GroupBox>
        <GroupBox title={text.contains}>
          <div class="list">
            <button type="button" class="filter" aria-pressed={query.contains === null} onclick={() => (query = { ...query, contains: null })}>
              {statusLabels.all}
            </button>
            {#each CONTENTS as contains (contains)}
              <button type="button" class="filter" aria-pressed={query.contains === contains} onclick={() => (query = { ...query, contains })}>
                {typeNames[contains]}
              </button>
            {/each}
          </div>
        </GroupBox>
      </aside>

      <main>
        <div class="toolbar">
          <label class="search">
            <Icon name="search" size={16} />
            <span class="visually-hidden">{text.searchThemes}</span>
            <input type="search" placeholder={text.searchThemes} bind:value={search} />
          </label>
          <span>{text.themeCount(themes.total)}</span>
          <button type="button" class="button" onclick={() => void startTheme()}>{text.newTheme}</button>
          <label class="sort">
            {text.sort}
            <select class="field" value={query.sort} onchange={(event) => (query = { ...query, sort: event.currentTarget.value as ThemeSort })}>
              {#each SORTS as sort (sort)}
                <option value={sort}>{text.sortNames[sort]}</option>
              {/each}
            </select>
          </label>
        </div>
        <div class="scroller" use:keepScroll={active}>
          <div class="grid">
            {#each themes.items as theme (theme.key)}
              <ThemeTile {theme} flash={flashes[theme.key] ?? null} open={theme.key === openKey} onOpen={() => (openKey = theme.key)} onDecide={(decision) => decide(theme, decision)} onMenu={(event) => openMenu(event, theme)} onEdit={() => edit(theme.key)} onAdopt={() => void adopt(theme)} />
            {/each}
          </div>
          {#if !themes.loading && themes.items.length === 0}
            <p class="empty">{text.nothingFound}</p>
          {/if}
          {#if !themes.complete}
            <div class="more" use:visible={() => void themes.more()}>{text.loading}</div>
          {/if}
        </div>
      </main>
    </div>
  </Window>

  {#if openKey !== null}
    <ThemePanel {selection} themeKey={openKey} {active} onEdit={edit} onAdopted={(key) => (openKey = key)} onMissing={() => (openKey = null)} />
  {:else}
    <Window title={text.themes} frame="grey" page="yellow" size="side">
      <p class="panel">{text.pickTheme}</p>
    </Window>
  {/if}
</div>
{#if menu}
  <ContextMenu x={menu.x} y={menu.y} label={menu.label} entries={menu.entries} onClose={closeMenu} />
{/if}

<style>
  .layout {
    flex: 1;
    min-height: 0;
    display: flex;
    gap: calc(3 * var(--pixel));
  }

  .content {
    flex: 1;
    min-height: 0;
    display: flex;
  }

  main {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    padding: 0 calc(4 * var(--pixel)) calc(4 * var(--pixel)) 0;
  }

  .sort {
    margin-left: auto;
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .scroller {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    background: var(--shade-mid-light);
    box-shadow: var(--bevel-inset);
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
    gap: calc(4 * var(--pixel));
    padding: calc(4 * var(--pixel));
  }

  .more {
    padding: calc(8 * var(--pixel));
    text-align: center;
  }
</style>
