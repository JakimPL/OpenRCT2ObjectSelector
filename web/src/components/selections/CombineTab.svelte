<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text, typeNames } from "../../lib/messages";
  import type { CombineResult, Operation } from "../../lib/types";
  import VennIcon from "./VennIcon.svelte";

  interface Props {
    onDone: () => void;
  }

  let { onDone }: Props = $props();
  const OPERATIONS: Operation[] = ["union", "intersection", "difference", "symmetric_difference"];
  const PREVIEW_DELAY = 200;

  const initialFirst = app.selection ?? app.selections[0]?.identifier ?? 0;
  let first = $state(initialFirst);
  let second = $state(app.selections.find((item) => item.identifier !== initialFirst)?.identifier ?? initialFirst);
  let operation = $state<Operation>("union");
  let edited = $state(false);
  let name = $state("");
  let preview = $state<CombineResult | null>(null);
  let busy = $state(false);

  let suggested = $derived(
    text.combinedName(
      nameOf(first),
      text.operationSymbols[operation],
      nameOf(second),
    ),
  );
  let over = $derived((preview?.kept ?? []).filter((item) => item.kept > item.limit));

  $effect(() => {
    if (!edited) name = suggested;
  });

  $effect(() => {
    const request = { first, second, operation };
    const timer = setTimeout(() => {
      void app.guard(async () => {
        preview = await api.combine(request.first, request.second, request.operation, "", true);
      });
    }, PREVIEW_DELAY);
    return () => clearTimeout(timer);
  });

  function nameOf(identifier: number): string {
    return app.selections.find((item) => item.identifier === identifier)?.name ?? "";
  }

  async function create(): Promise<void> {
    busy = true;
    const saved = await app.save(async () => {
      const result = await api.combine(first, second, operation, name.trim(), false);
      await app.reloadSelections();
      if (result.selection) {
        await app.choose(result.selection.identifier);
        app.notify(text.created(result.selection.name), null);
      }
    });
    busy = false;
    if (saved) onDone();
  }
</script>

<div class="stack">
  <div class="pickers">
    <label class="field-label">
      {text.first}
      <select class="field" bind:value={first}>
        {#each app.selections as item (item.identifier)}<option value={item.identifier}>{item.name}</option>{/each}
      </select>
    </label>
    <label class="field-label">
      {text.second}
      <select class="field" bind:value={second}>
        {#each app.selections as item (item.identifier)}<option value={item.identifier}>{item.name}</option>{/each}
      </select>
    </label>
  </div>
  <div class="operations" role="radiogroup" aria-label={text.operation}>
    {#each OPERATIONS as item (item)}
      <button type="button" role="radio" aria-checked={operation === item} class="operation" onclick={() => (operation = item)}>
        <VennIcon operation={item} />
        <span class="operation-name">{text.operations[item][0]}</span>
        <span class="faint">{text.operations[item][1]}</span>
      </button>
    {/each}
  </div>
  <span class="faint">{text.combineHint}</span>
  <section class="preview" aria-label={text.preview}>
    <h2>{text.preview}</h2>
    {#if preview}
      <span class="muted">{text.previewThemes(preview.themes)}</span>
      {#if preview.kept.length === 0}
        <span class="muted">{text.nothingKept}</span>
      {:else}
        <ul>
          {#each preview.kept as item (item.object_type)}
            <li class:bad={item.kept > item.limit}>
              <span>{typeNames[item.object_type]}</span>
              <span>{item.kept.toLocaleString("en-US")} <span class="faint">of {item.limit.toLocaleString("en-US")}</span></span>
            </li>
          {/each}
        </ul>
      {/if}
      {#each over as item (item.object_type)}
        <p class="notice bad">{text.overLimit(typeNames[item.object_type], item.limit, item.kept - item.limit)}</p>
      {/each}
    {/if}
  </section>
  <label class="field-label">{text.name}<input class="field" bind:value={name} oninput={() => (edited = true)} /></label>
  <div class="row end">
    <button type="button" class="button primary" disabled={busy || !name.trim()} onclick={create}>{text.createSelection}</button>
  </div>
</div>

<style>
  .pickers {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
  }

  .operations {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
  }

  .operation {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
    padding: 10px 12px;
    background: var(--raised);
    border: 1px solid var(--border);
    border-radius: 10px;
    text-align: left;
    transition: border-color 120ms ease, transform 120ms ease;
  }

  .operation:hover {
    border-color: #47505e;
  }

  .operation:active {
    transform: scale(0.97);
  }

  .operation[aria-checked="true"] {
    border-color: var(--accent);
    background: #2c2a22;
  }

  .operation-name {
    font-weight: 600;
  }

  .preview {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 12px 14px;
    background: var(--background);
    border: 1px solid var(--border);
    border-radius: 10px;
  }

  h2 {
    margin: 0;
    font-size: 15px;
  }

  ul {
    margin: 0;
    padding: 0;
    list-style: none;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 4px 20px;
  }

  li {
    display: flex;
    justify-content: space-between;
    gap: 8px;
  }

  li.bad {
    color: var(--reject-text);
    font-weight: 600;
  }
</style>
