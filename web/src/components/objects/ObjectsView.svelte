<script lang="ts">
  import { api } from "../../lib/api";
  import { app, recall, remember } from "../../lib/app.svelte";
  import { issueLabels, statusLabels, text, typeNames } from "../../lib/messages";
  import { PagedList } from "../../lib/paged.svelte";
  import type { Decision, IssueCode, ObjectCard, ObjectQuery, ObjectSort, ObjectType, StatusFilter } from "../../lib/types";
  import { visible } from "../../lib/visible";
  import Icon from "../Icon.svelte";
  import { decisionMessage, flashOf, optimistic, type Flash } from "./decisions";
  import FilesPanel from "./FilesPanel.svelte";
  import ObjectPanel from "./ObjectPanel.svelte";
  import ObjectTile from "./ObjectTile.svelte";

  interface Props {
    selection: number;
  }

  let { selection }: Props = $props();

  const STATUSES: StatusFilter[] = ["all", "undecided", "kept", "partly", "rejected"];
  const SORTS: ObjectSort[] = ["name", "theme", "author", "colors", "quality"];
  const SEARCH_DELAY = 250;
  const FLASH_DURATION = 450;
  const TYPING_TARGETS = new Set(["INPUT", "SELECT", "TEXTAREA"]);
  const DEFAULT_QUERY: ObjectQuery = {
    object_type: "scenery_small",
    text: "",
    by_set: true,
    status: "all",
    theme: "all",
    problem: null,
    sort: "name",
  };

  const initialQuery = recall("objects-query", DEFAULT_QUERY);
  let query = $state<ObjectQuery>(initialQuery);
  let search = $state(initialQuery.text);
  let focus = $state(0);
  let shownKey = $state<string | null>(null);
  let filesOpen = $state(recall("files-panel", { open: false }).open);
  let flashes = $state<Record<string, Flash>>({});
  const objects = new PagedList<ObjectCard>((offset, limit) => api.objects(selection, query, offset, limit));
  let lastSignature = "";

  let types = $derived((app.summary?.types ?? []).filter((item) => item.object_type !== "scenery_group"));
  let budget = $derived(app.summary?.types.find((item) => item.object_type === query.object_type) ?? null);
  let focused = $derived(objects.items[focus] ?? null);
  let panelKey = $derived(shownKey ?? focused?.key ?? null);

  $effect(() => {
    const value = search;
    const timer = setTimeout(() => {
      if (value.trim() !== query.text) query = { ...query, text: value.trim() };
    }, SEARCH_DELAY);
    return () => clearTimeout(timer);
  });

  $effect(() => {
    remember("objects-query", query);
  });

  $effect(() => {
    remember("files-panel", { open: filesOpen });
  });

  $effect(() => {
    const signature = `${selection}|${JSON.stringify(query)}`;
    void app.revision;
    const sameView = signature === lastSignature;
    lastSignature = signature;
    if (!sameView) {
      focus = 0;
      shownKey = null;
    }
    const keptKey = sameView ? objects.items[focus]?.key : undefined;
    void app.guard(async () => {
      await objects.reload(sameView);
      const index = keptKey === undefined ? -1 : objects.items.findIndex((item) => item.key === keptKey);
      if (index >= 0) focus = index;
      else focus = Math.min(focus, Math.max(0, objects.items.length - 1));
    });
  });

  function setQuery(change: Partial<ObjectQuery>): void {
    query = { ...query, ...change };
  }

  function move(step: number): void {
    shownKey = null;
    focus = Math.max(0, Math.min(objects.items.length - 1, focus + step));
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
      app.notify(decisionMessage(card.name, decision, colors), async () => {
        await api.restoreObjects(selection, result.previous);
      });
    });
    if (!saved) objects.patch(card.key, card);
    app.changed();
  }

  function onKey(event: KeyboardEvent): void {
    const target = event.target as HTMLElement;
    const blocked = app.exportOpen || app.selectionsOpen || event.ctrlKey || event.metaKey || event.altKey;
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
  <aside class="sidebar" aria-label={text.objectTypes}>
    <div class="sidebar-group">
      <span class="label">{text.objectTypes}</span>
      {#each types as item (item.object_type)}
        <button type="button" class="filter" aria-pressed={query.object_type === item.object_type} onclick={() => setQuery({ object_type: item.object_type as ObjectType })}>
          {typeNames[item.object_type]}<span class="count">{(query.by_set ? item.sets : item.objects).toLocaleString("en-US")}</span>
        </button>
      {/each}
    </div>
    <div class="sidebar-group">
      <span class="label">{text.decision}</span>
      {#each STATUSES as status (status)}
        <button type="button" class="filter" aria-pressed={query.status === status} onclick={() => setQuery({ status })}>{statusLabels[status]}</button>
      {/each}
    </div>
    <div class="sidebar-group">
      <span class="label">{text.problemsFound}</span>
      <button type="button" class="filter" aria-pressed={query.problem === null} onclick={() => setQuery({ problem: null })}>{statusLabels.all}</button>
      {#each app.summary?.problems ?? [] as problem (problem.code)}
        <button type="button" class="filter" aria-pressed={query.problem === problem.code} onclick={() => setQuery({ problem: problem.code as IssueCode })}>
          {issueLabels[problem.code]}<span class="count">{problem.count.toLocaleString("en-US")}</span>
        </button>
      {/each}
    </div>
  </aside>

  <main>
    <div class="toolbar">
      <label class="search">
        <Icon name="search" size={16} />
        <span class="visually-hidden">{text.searchObjects}</span>
        <input type="search" placeholder={text.searchObjects} bind:value={search} />
      </label>
      <button type="button" class="chip" aria-pressed={query.by_set} onclick={() => setQuery({ by_set: !query.by_set })}>
        {#if query.by_set}<Icon name="check" />{/if}{text.oneCardPerSet}
      </button>
      <button type="button" class="chip" aria-pressed={query.theme === "without_theme"} onclick={() => setQuery({ theme: query.theme === "without_theme" ? "all" : "without_theme" })}>
        {#if query.theme === "without_theme"}<Icon name="check" />{/if}{text.onlyWithoutTheme}
      </button>
      <label class="sort muted">
        {text.sort}
        <select class="field" value={query.sort} onchange={(event) => setQuery({ sort: event.currentTarget.value as ObjectSort })}>
          {#each SORTS as sort (sort)}<option value={sort}>{text.sortNames[sort]}</option>{/each}
        </select>
      </label>
    </div>
    <div class="status muted">
      <span class="heading type-name">{typeNames[query.object_type]}</span>
      {#if budget}<span>{text.setsSummary(budget.objects, budget.sets)}</span>{/if}
      <span>· {objects.total.toLocaleString("en-US")} shown</span>
      {#if budget}
        <div class="budget">
          <span>{text.kept_of_allowed(budget.kept, budget.limit)}</span>
          <div class="meter" class:over={budget.kept > budget.limit}><div style:width="{Math.min(100, (budget.kept / budget.limit) * 100)}%"></div></div>
        </div>
      {/if}
    </div>
    <div class="grid">
      {#each objects.items as card, index (card.key)}
        <ObjectTile
          {card}
          {index}
          focused={index === focus && shownKey === null}
          flash={flashes[card.key] ?? null}
          onFocus={() => {
            focus = index;
            shownKey = null;
          }}
          onKeep={() => decide(index, card.own === "keep" ? null : "keep", false)}
          onReject={() => decide(index, card.own === "reject" ? null : "reject", query.by_set)}
        />
      {/each}
    </div>
    {#if !objects.loading && objects.items.length === 0}<p class="empty">{text.nothingFound}</p>{/if}
    {#if !objects.complete}<div class="more" use:visible={() => void objects.more()}>{text.loading}</div>{/if}
  </main>

  {#if panelKey !== null}
    <ObjectPanel
      {selection}
      objectKey={panelKey}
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
    <aside class="panel"><p class="muted">{text.pickObject}</p></aside>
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

  .status {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px;
    padding: 12px 20px;
  }

  .type-name {
    font-size: 20px;
    color: var(--text);
  }

  .budget {
    margin-left: auto;
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .budget .meter {
    width: 160px;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(156px, 1fr));
    gap: 12px;
    padding: 4px 20px 28px;
  }

  .more {
    padding: 20px;
    color: var(--faint);
    text-align: center;
  }
</style>
