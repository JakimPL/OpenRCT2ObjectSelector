<script lang="ts">
  import { onMount, untrack } from "svelte";

  import { api } from "../../lib/api";
  import { app, RIDE_LISTINGS } from "../../lib/app.svelte";
  import { recall, remember } from "../../lib/storage";
  import { issueLabels, listingGroupNames, listingNames, statusLabels, text } from "../../lib/messages";
  import { PagedList } from "../../lib/paged.svelte";
  import type {
    Decision,
    IssueCode,
    Listing,
    ListingGroup,
    ObjectCard,
    ObjectQuery,
    ObjectSort,
    RideFacets,
    StatusFilter,
  } from "../../lib/types";
  import { keepScroll } from "../../lib/scroll";
  import { visible } from "../../lib/visible";
  import GroupBox from "../GroupBox.svelte";
  import Icon from "../Icon.svelte";
  import Window from "../Window.svelte";
  import ContextMenu from "../ContextMenu.svelte";
  import { decisionMessage, flashOf, optimistic, reversals, type Flash } from "./decisions";
  import { decisionEntries, menuAt, removalEntries, type OpenMenu } from "./menus";
  import FilesPanel from "./FilesPanel.svelte";
  import ObjectPanel from "./ObjectPanel.svelte";
  import ObjectTile from "./ObjectTile.svelte";
  import RideFilters from "./RideFilters.svelte";

  interface Props {
    selection: number;
    scope: "objects" | "rides";
    /** Whether this view is the one on screen; a hidden view keeps its place and catches up when shown. */
    active: boolean;
  }

  let { selection, scope, active }: Props = $props();

  const STATUSES: StatusFilter[] = ["all", "undecided", "kept", "partly", "rejected"];
  const SORTS: ObjectSort[] = ["name", "theme", "author", "colors", "quality"];
  const RIDE_SORTS: ObjectSort[] = ["name", "ride_type", "author", "colors", "quality"];
  const PLAIN_SORTS: ObjectSort[] = ["name", "author", "colors", "quality"];
  const GROUPS: ListingGroup[] = ["scenery", "rides", "paths", "land", "park"];
  const NO_FACETS: RideFacets = { categories: [], ride_types: [], shop_items: [] };
  const SEARCH_DELAY = 250;
  const FLASH_DURATION = 450;
  const TYPING_TARGETS = new Set(["INPUT", "SELECT", "TEXTAREA"]);
  const inRides = untrack(() => scope) === "rides";
  const DEFAULT_QUERY: ObjectQuery = {
    listing: inRides ? "ride" : "scenery_small",
    text: "",
    by_set: true,
    status: "all",
    theme: "all",
    problem: null,
    sort: "name",
    category: null,
    ride_type: null,
    sells: null,
    group_by_ride_type: false,
  };

  /** The filters last used in each listing, so coming back to rides restores the ride filters. */
  const STORAGE_NAME = inRides ? "rides-view" : "objects-view";
  const remembered = recall(STORAGE_NAME, {
    listing: DEFAULT_QUERY.listing,
    queries: {} as Partial<Record<Listing, ObjectQuery>>,
  });
  const belongsHere = (candidate: Listing): boolean => RIDE_LISTINGS.includes(candidate) === inRides;
  const startListing = belongsHere(remembered.listing) ? remembered.listing : DEFAULT_QUERY.listing;
  const initialQuery: ObjectQuery = {
    ...DEFAULT_QUERY,
    ...remembered.queries[startListing],
    listing: startListing,
  };
  let queries = $state(remembered.queries);
  let query = $state<ObjectQuery>(initialQuery);
  let facets = $state<RideFacets>(NO_FACETS);
  let search = $state(initialQuery.text);
  let focus = $state(0);
  let shownKey = $state<string | null>(null);
  let filesOpen = $state(recall("files-panel", { open: false }).open);
  let flashes = $state<Record<string, Flash>>({});
  let menu = $state<OpenMenu | null>(null);
  const objects = new PagedList<ObjectCard>((offset, limit) => api.objects(selection, query, offset, limit));
  let lastSignature = "";
  let loadedRevision = -1;
  /** An object asked for from another view, shown once its listing has loaded. */
  let pendingShown: string | null = null;
  let focusedKey: string | undefined;
  let reloads = 0;

  let listings = $derived((app.summary?.listings ?? []).filter((item) => (item.group === "rides") === inRides));
  let listing = $derived(listings.find((item) => item.listing === query.listing) ?? null);
  let budget = $derived(app.summary?.types.find((item) => item.object_type === listing?.object_type) ?? null);
  let focused = $derived(objects.items[focus] ?? null);
  let panelKey = $derived(shownKey ?? focused?.key ?? null);
  const isRides = inRides;
  const frame = inRides ? "red" : "purple";
  let sorts = $derived(isRides ? RIDE_SORTS : listing?.themeable ? SORTS : PLAIN_SORTS);
  let grouped = $derived(isRides && query.group_by_ride_type);

  $effect(() => {
    const value = search;
    const timer = setTimeout(() => {
      if (value.trim() !== query.text) query = { ...query, text: value.trim() };
    }, SEARCH_DELAY);
    return () => clearTimeout(timer);
  });

  $effect(() => {
    remember(STORAGE_NAME, { listing: query.listing, queries: { ...untrack(() => queries), [query.listing]: query } });
  });

  onMount(() => {
    void app.guard(async () => {
      facets = await api.rideFacets();
    });
  });

  $effect(() => {
    remember("files-panel", { open: filesOpen });
  });

  /** Opens an object another view asked for, switching to its listing first when needed. */
  $effect(() => {
    const request = app.revealed;
    if (request === null || !active || !belongsHere(request.listing)) return;
    untrack(() => {
      app.revealed = null;
      const loaded = lastSignature !== "";
      if (loaded && query.listing === request.listing) {
        shownKey = request.key;
        return;
      }
      pendingShown = request.key;
      if (query.listing !== request.listing) chooseListing(request.listing);
    });
  });

  $effect(() => {
    const signature = `${selection}|${JSON.stringify(query)}`;
    const revision = app.revision;
    if (!active) return;
    const sameView = signature === lastSignature;
    if (sameView && revision === loadedRevision) return;
    lastSignature = signature;
    loadedRevision = revision;
    if (!sameView) {
      focus = 0;
      focusedKey = undefined;
      shownKey = pendingShown;
      pendingShown = null;
    }
    const reload = ++reloads;
    // Reloading reads the list it replaces; untracked, so the new list does not start another reload.
    untrack(() => {
      void app.guard(async () => {
        await objects.reload(sameView);
        if (reload === reloads) restoreFocus();
      });
    });
  });

  /** Puts the outline on a card and remembers which object it is, so a refreshed list can find it again. */
  function setFocus(index: number): void {
    focus = index;
    focusedKey = objects.items[index]?.key;
  }

  /** After the list was refreshed, keeps the outline on the same object, or on the nearest card if it left. */
  function restoreFocus(): void {
    const index = focusedKey === undefined ? -1 : objects.items.findIndex((item) => item.key === focusedKey);
    setFocus(index >= 0 ? index : Math.min(focus, Math.max(0, objects.items.length - 1)));
  }

  function setQuery(change: Partial<ObjectQuery>): void {
    query = { ...query, ...change };
  }

  /** Switches to another kind of object, bringing back the filters last used there. */
  function chooseListing(next: Listing): void {
    queries = { ...queries, [query.listing]: query };
    query = { ...DEFAULT_QUERY, by_set: query.by_set, ...queries[next], listing: next };
    search = query.text;
  }

  /** A card's choices, matching its keys: keep takes one color, the others the whole card. */
  function openMenu(event: MouseEvent, card: ObjectCard, index: number): void {
    const decisions = decisionEntries(card.own, listing?.themeable ?? false, (decision) =>
      void decide(index, decision, decision !== "keep" && query.by_set),
    );
    const scope = query.by_set ? "color_set" : "object";
    menu = menuAt(event, card.name, [...decisions, ...removalEntries(card.key, card.removable, scope)]);
  }

  function closeMenu(): void {
    const trigger = menu?.trigger;
    menu = null;
    trigger?.focus();
  }

  $effect(() => {
    if (shownKey !== null && app.removed.has(shownKey)) shownKey = null;
  });

  function move(step: number): void {
    shownKey = null;
    setFocus(Math.max(0, Math.min(objects.items.length - 1, focus + step)));
    document.getElementById(`card-${focus}`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    if (focus >= objects.items.length - 4) void objects.more();
  }

  function flash(key: string, kind: Flash): void {
    flashes = { ...flashes, [key]: kind };
    setTimeout(() => {
      const { [key]: _, ...rest } = flashes;
      flashes = rest;
    }, FLASH_DURATION);
  }

  /** Shows a decision at once, moves the outline on, then saves it; a failed save puts the card back. */
  async function decide(index: number, decision: Decision | null, allColors: boolean): Promise<void> {
    const card = objects.items[index];
    if (!card) return;
    objects.patch(card.key, optimistic(decision));
    flash(card.key, flashOf(decision));
    if (index === focus && shownKey === null) move(1);
    const colors = allColors ? card.colors : 1;
    const saved = await app.save(async () => {
      const result = await api.decideObject(selection, card.key, decision, allColors);
      app.notify(decisionMessage(card.name, decision, colors), () =>
        api.restoreObjects(selection, reversals(result.previous, decision)),
      );
    });
    if (!saved) objects.patch(card.key, card);
    app.changed();
  }

  function onKey(event: KeyboardEvent): void {
    const target = event.target as HTMLElement;
    const blocked = !active || app.dialogOpen || event.ctrlKey || event.metaKey || event.altKey;
    if (TYPING_TARGETS.has(target.tagName) || blocked) return;
    const actions: Record<string, () => void> = {
      k: () => void decide(focus, "keep", false),
      a: () => void decide(focus, "keep", true),
      r: () => void decide(focus, "reject", query.by_set),
      l: () => void decide(focus, "undecided", query.by_set),
      f: () => void decide(focus, null, query.by_set),
      z: () => void app.undoLast(),
      ArrowRight: () => move(1),
      ArrowLeft: () => move(-1),
    };
    const action = actions[event.key.length === 1 ? event.key.toLowerCase() : event.key];
    if (action) {
      event.preventDefault();
      action();
    }
  }
</script>

<svelte:window onkeydown={onKey} />

<div class="layout">
  <Window title={(inRides ? text.ridesWindow : text.objectsWindow)(listingNames[query.listing])} {frame} page={inRides ? "red" : "grey"} size="fill">
    <div class="content">
      <aside class="sidebar" aria-label={text.objectTypes}>
        <GroupBox title={text.objectTypes}>
          {#each GROUPS as group (group)}
            {@const members = listings.filter((item) => item.group === group)}
            {#if members.length}
              <span class="group-name">{listingGroupNames[group]}</span>
              <div class="list">
                {#each members as item (item.listing)}
                  <button type="button" class="filter" aria-pressed={query.listing === item.listing} onclick={() => chooseListing(item.listing)}>
                    {listingNames[item.listing]}<span class="count">{(query.by_set ? item.sets : item.objects).toLocaleString("en-US")}</span>
                  </button>
                {/each}
              </div>
            {/if}
          {/each}
        </GroupBox>
        <GroupBox title={text.decision}>
          <div class="list">
            {#each STATUSES as status (status)}
              <button type="button" class="filter" aria-pressed={query.status === status} onclick={() => setQuery({ status })}>{statusLabels[status]}</button>
            {/each}
          </div>
        </GroupBox>
        <GroupBox title={text.problemsFound}>
          <div class="list">
            <button type="button" class="filter" aria-pressed={query.problem === null} onclick={() => setQuery({ problem: null })}>{statusLabels.all}</button>
            {#each app.summary?.problems ?? [] as problem (problem.code)}
              <button type="button" class="filter" aria-pressed={query.problem === problem.code} onclick={() => setQuery({ problem: problem.code as IssueCode })}>
                {issueLabels[problem.code]}<span class="count">{problem.count.toLocaleString("en-US")}</span>
              </button>
            {/each}
          </div>
        </GroupBox>
      </aside>

      <main>
        <RideFilters {query} {facets} onChange={setQuery} />
        <div class="toolbar">
          <label class="search">
            <Icon name="search" size={16} />
            <span class="visually-hidden">{text.searchObjects}</span>
            <input type="search" placeholder={text.searchObjects} bind:value={search} />
          </label>
          <button type="button" class="chip" aria-pressed={query.by_set} onclick={() => setQuery({ by_set: !query.by_set })}>{text.oneCardPerSet}</button>
          {#if listing?.themeable}
            <button type="button" class="chip" aria-pressed={query.theme === "without_theme"} onclick={() => setQuery({ theme: query.theme === "without_theme" ? "all" : "without_theme" })}>
              {text.onlyWithoutTheme}
            </button>
          {/if}
          <label class="sort">
            {text.sort}
            <select class="field" value={query.sort} onchange={(event) => setQuery({ sort: event.currentTarget.value as ObjectSort })}>
              {#each sorts as sort (sort)}<option value={sort}>{text.sortNames[sort]}</option>{/each}
            </select>
          </label>
        </div>
        <div class="status">
          {#if listing}<span>{text.setsSummary(listing.objects, listing.sets)}</span>{/if}
          <span>{text.shown(objects.total)}</span>
          {#if budget}
            <div class="budget">
              <span>{text.kept_of_allowed(budget.kept, budget.limit)}</span>
              <div class="meter" class:over={budget.kept > budget.limit}><div style:width="{Math.min(100, (budget.kept / budget.limit) * 100)}%"></div></div>
            </div>
          {/if}
        </div>
        <div class="scroller" use:keepScroll={active}>
          <div class="grid">
            {#each objects.items as card, index (card.key)}
              {#if grouped && card.ride_type !== objects.items[index - 1]?.ride_type}
                <h3 class="group-heading">{card.ride_type ?? text.otherRides}</h3>
              {/if}
              <ObjectTile
                {card}
                {index}
                focused={index === focus && shownKey === null}
                flash={flashes[card.key] ?? null}
                onFocus={() => {
                  setFocus(index);
                  shownKey = null;
                }}
                onKeep={() => decide(index, card.own === "keep" ? null : "keep", false)}
                onReject={() => decide(index, card.own === "reject" ? null : "reject", query.by_set)}
                onMenu={(event) => openMenu(event, card, index)}
              />
            {/each}
          </div>
          {#if !objects.loading && objects.items.length === 0}<p class="empty">{text.nothingFound}</p>{/if}
          {#if !objects.complete}<div class="more" use:visible={() => void objects.more()}>{text.loading}</div>{/if}
        </div>
      </main>
    </div>
  </Window>

  {#if panelKey !== null}
    <ObjectPanel
      {selection}
      objectKey={panelKey}
      {active}
      frame={inRides ? "red" : "grey"}
      filesOpen={filesOpen}
      onToggleFiles={() => (filesOpen = !filesOpen)}
      onShow={(key) => (shownKey = key)}
      onDecideFocused={(decision, allColors) => decide(focus, decision, allColors)}
      onNext={() => move(1)}
      focusedCard={shownKey === null}
    />
    {#if filesOpen}
      <FilesPanel {selection} objectKey={panelKey} onClose={() => (filesOpen = false)} />
    {/if}
  {:else}
    <Window title={inRides ? text.rides : text.objects} frame={inRides ? "red" : "grey"} page="yellow" size="side">
      <p class="panel">{text.pickObject}</p>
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

  .status {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(2 * var(--pixel)) calc(8 * var(--pixel));
    padding: 0 calc(4 * var(--pixel)) calc(4 * var(--pixel));
  }

  .budget {
    margin-left: auto;
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .budget .meter {
    width: 160px;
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
    grid-template-columns: repeat(auto-fill, minmax(176px, 1fr));
    gap: calc(4 * var(--pixel));
    padding: calc(4 * var(--pixel));
  }

  .group-name {
    opacity: 0.8;
  }

  .group-heading {
    grid-column: 1 / -1;
    margin: calc(2 * var(--pixel)) 0 0;
    padding: calc(2 * var(--pixel)) calc(4 * var(--pixel));
    font: inherit;
    background: var(--shade-mid-dark);
    color: var(--shade-lightest);
    box-shadow: var(--bevel-inset);
  }

  .more {
    padding: calc(8 * var(--pixel));
    text-align: center;
  }
</style>
