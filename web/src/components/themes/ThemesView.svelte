<script lang="ts">
  import { untrack } from "svelte";

  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { recall, remember } from "../../lib/storage";
  import { sourceLabels, statusLabels, text, typeNames } from "../../lib/messages";
  import { Marks } from "../../lib/marks.svelte";
  import { PagedList } from "../../lib/paged.svelte";
  import { tray } from "../../lib/theme-tray.svelte";
  import type { ThemeDecision, ObjectType, SourceFilter, StatusFilter, ThemeCard, ThemeQuery, ThemeSort } from "../../lib/types";
  import { keepScroll } from "../../lib/scroll";
  import { visible } from "../../lib/visible";
  import GroupBox from "../GroupBox.svelte";
  import Icon from "../Icon.svelte";
  import MarkBar from "../MarkBar.svelte";
  import Window from "../Window.svelte";
  import ContextMenu from "../ContextMenu.svelte";
  import { flashOf, reversals, type Flash } from "../objects/decisions";
  import { saveThemeDecision, themesMessage, toggledDecision } from "../../lib/theme-decisions";
  import {
    markedRemovalEntries,
    markEntries,
    menuAt,
    themeDecisionEntries,
    themeRemovalEntries,
    yourThemeEntries,
    type OpenMenu,
  } from "../objects/menus";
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
  const TYPING_TARGETS = new Set(["INPUT", "SELECT", "TEXTAREA"]);

  const initialQuery = recall("themes-query", DEFAULT_QUERY);
  let query = $state<ThemeQuery>(initialQuery);
  let search = $state(initialQuery.text);
  let openKey = $state<string | null>(recall("open-theme", { key: null as string | null }).key);
  let flashes = $state<Record<string, Flash>>({});
  let menu = $state<OpenMenu | null>(null);
  const themes = new PagedList<ThemeCard>((offset, limit) => api.themes(selection, query, offset, limit));
  /** Themes marked for an action on all of them. */
  const marks = new Marks("themes");
  let hovered = $state<number | null>(null);
  let shiftHeld = $state(false);
  let marked = $derived(marks.shown(themes.items));
  let wouldMark = $derived.by((): ReadonlySet<string> => {
    if (!shiftHeld || hovered === null) return new Set();
    return marks.wouldMark(themes.items, hovered);
  });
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
    const next = toggledDecision(theme.decision, decision);
    themes.patch(theme.key, { decision: next });
    flash(theme.key, flashOf(next));
    if (!(await saveThemeDecision(selection, theme, next))) themes.patch(theme.key, theme);
  }

  /** Saves one decision for every marked theme shown, with one notice and one undo; a failed save puts them back. */
  async function decideMarked(decision: ThemeDecision | null): Promise<void> {
    const cards = marks.shown(themes.items);
    if (cards.length === 0) return;
    for (const card of cards) {
      themes.patch(card.key, { decision });
      flash(card.key, flashOf(decision));
    }
    const saved = await app.save(async () => {
      const result = await api.decideThemes(selection, cards.map((card) => card.key), decision);
      app.notify(themesMessage(Object.keys(result.previous).length, decision), () =>
        api.restoreThemes(selection, reversals(result.previous, decision)),
      );
    });
    if (!saved) for (const card of cards) themes.patch(card.key, card);
    app.changed();
  }

  function markTheme(event: MouseEvent, index: number): void {
    const theme = themes.items[index];
    if (theme === undefined) return;
    if (event.shiftKey) marks.markRun(themes.items, index);
    else marks.toggle(theme.key);
  }

  /** Asks to take the marked themes you added out of the library; their objects stay. */
  function removeMarked(): void {
    if (!marked.some((theme) => theme.removable)) return;
    void app.requestRemoval(marked.map((theme) => theme.key), "object");
  }

  /** The menu of a marked theme while several are marked: every choice acts on all the marked themes shown. */
  function openMarkedMenu(event: MouseEvent): void {
    const decisions = [
      { label: text.keepTheme, checked: null, run: () => void decideMarked("keep") },
      { label: text.rejectTheme, checked: null, run: () => void decideMarked("reject") },
      { label: text.clearChoice, checked: null, run: () => void decideMarked(null) },
    ];
    const removal = markedRemovalEntries(
      marked.map((theme) => theme.key),
      marked.some((theme) => theme.removable),
      "object",
      () => marks.clear(),
    );
    menu = menuAt(event, text.markedMenu(marked.length), [...decisions, ...removal]);
  }

  function openMenu(event: MouseEvent, theme: ThemeCard): void {
    if (marks.has(theme.key) && marked.length > 1) {
      openMarkedMenu(event);
      return;
    }
    const decisions = themeDecisionEntries(theme, (decision) => void decide(theme, decision));
    const yours = theme.editable
      ? yourThemeEntries(
          () => edit(theme.key),
          () => app.askThemeDeletion(theme.key, theme.name),
        )
      : themeRemovalEntries(theme);
    const marking = markEntries(marks.has(theme.key), () => marks.toggle(theme.key));
    menu = menuAt(event, theme.name, [...decisions, ...marking, ...yours]);
  }

  function closeMenu(): void {
    const trigger = menu?.trigger;
    menu = null;
    trigger?.focus();
  }

  $effect(() => {
    if (openKey !== null && app.removed.has(openKey)) openKey = null;
  });

  $effect(() => {
    const removed = app.removed;
    untrack(() => marks.drop(removed));
  });

  /** Opens a theme of yours in the tray on the Objects view, where its objects are picked. */
  function edit(key: string): void {
    tray.open(key);
    app.show("objects");
  }

  async function adopt(theme: ThemeCard): Promise<void> {
    const adopted = await tray.adopt(theme.key);
    if (adopted !== null) openKey = adopted;
  }

  async function startTheme(): Promise<void> {
    await tray.start(selection, []);
    app.show("objects");
  }

  function track(event: KeyboardEvent | MouseEvent): void {
    if (event.shiftKey !== shiftHeld) shiftHeld = event.shiftKey;
  }

  /** Space marks the open theme; Shift+K, R and F decide every marked theme; Esc clears the marks. */
  function onKey(event: KeyboardEvent): void {
    track(event);
    const target = event.target as HTMLElement;
    if (!active || TYPING_TARGETS.has(target.tagName) || app.dialogOpen || event.altKey) return;
    const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
    if (event.ctrlKey || event.metaKey) {
      if (key !== "a") return;
      event.preventDefault();
      marks.add(themes.items.map((theme) => theme.key));
      return;
    }
    const actions: Record<string, () => void> = {
      z: () => void app.undoLast(),
      " ": () => {
        if (openKey !== null && themes.items.some((theme) => theme.key === openKey)) marks.toggle(openKey);
      },
      Escape: () => {
        if (menu === null) marks.clear();
      },
    };
    const several: Record<string, () => void> = {
      k: () => void decideMarked("keep"),
      r: () => void decideMarked("reject"),
      f: () => void decideMarked(null),
    };
    const action = actions[key] ?? (event.shiftKey ? several[key] : undefined);
    if (action) {
      event.preventDefault();
      action();
    }
  }
</script>

<svelte:window onkeydown={onKey} onkeyup={track} onpointermove={track} onblur={() => (shiftHeld = false)} />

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
        <MarkBar
          shown={themes.items.length}
          marked={marked.length}
          waiting={marks.waiting(themes.items)}
          onToggleAll={() => marks.toggleAll(themes.items)}
          onClear={() => marks.clear()}
        >
          <button type="button" class="button keep" disabled={marked.length === 0} onclick={() => void decideMarked("keep")}>{text.keep}</button>
          <button type="button" class="button reject" disabled={marked.length === 0} onclick={() => void decideMarked("reject")}>{text.reject}</button>
          <button type="button" class="button" disabled={marked.length === 0} onclick={() => void decideMarked(null)}>{text.clearChoice}</button>
          <span class="tool-divider" aria-hidden="true"></span>
          <button
            type="button"
            class="button"
            title={text.removeMarkedThemesHint}
            disabled={!marked.some((theme) => theme.removable)}
            onclick={removeMarked}
          >
            {text.removeMarked}
          </button>
        </MarkBar>
        <div class="scroller" use:keepScroll={active}>
          <div class="grid">
            {#each themes.items as theme, index (theme.key)}
              <ThemeTile
                {theme}
                flash={flashes[theme.key] ?? null}
                open={theme.key === openKey}
                marked={marks.has(theme.key)}
                wouldMark={wouldMark.has(theme.key)}
                onOpen={() => (openKey = theme.key)}
                onMark={(event) => markTheme(event, index)}
                onHover={(inside) => (hovered = inside ? index : hovered === index ? null : hovered)}
                onDecide={(decision) => decide(theme, decision)}
                onMenu={(event) => openMenu(event, theme)}
                onEdit={() => edit(theme.key)}
                onAdopt={() => void adopt(theme)}
              />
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
