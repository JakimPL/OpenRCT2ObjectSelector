<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import type { Selection } from "../../lib/types";

  interface Props {
    onDone: () => void;
  }

  let { onDone }: Props = $props();
  let editing = $state<number | null>(null);
  let draft = $state("");
  let deleting = $state<number | null>(null);

  async function open(item: Selection): Promise<void> {
    await app.choose(item.identifier);
    onDone();
  }

  async function rename(item: Selection): Promise<void> {
    const name = draft.trim();
    editing = null;
    if (!name || name === item.name) return;
    await app.save(async () => {
      await api.renameSelection(item.identifier, name);
      await app.reloadSelections();
    });
  }

  async function duplicate(item: Selection): Promise<void> {
    await app.save(async () => {
      const created = await api.duplicateSelection(item.identifier, text.copyName(item.name));
      await app.reloadSelections();
      app.notify(text.created(created.name), null);
    });
  }

  async function remove(item: Selection): Promise<void> {
    deleting = null;
    await app.save(async () => {
      await api.deleteSelection(item.identifier);
      await app.reloadSelections();
      if (app.selections.length === 0) await app.createSelection(text.defaultParkName);
      else if (item.identifier === app.selection) await app.choose(app.selections[0]?.identifier ?? item.identifier);
    });
  }

  async function createEmpty(): Promise<void> {
    const name = window.prompt(text.newSelectionPrompt);
    if (name?.trim()) await app.createSelection(name.trim());
  }
</script>

<div class="stack">
  <ul>
    {#each app.selections as item (item.identifier)}
      <li class:current={item.identifier === app.selection} class:scheme-red={deleting === item.identifier}>
        {#if editing === item.identifier}
          <form class="row grow" onsubmit={(event) => { event.preventDefault(); void rename(item); }}>
            <input class="field grow" bind:value={draft} aria-label={text.name} />
            <button type="submit" class="button primary">{text.save}</button>
            <button type="button" class="button" onclick={() => (editing = null)}>{text.cancel}</button>
          </form>
        {:else if deleting === item.identifier}
          <span class="grow">{text.confirmDelete(item.name)}</span>
          <button type="button" class="button reject on" onclick={() => remove(item)}>{text.yesDelete}</button>
          <button type="button" class="button" onclick={() => (deleting = null)}>{text.keepIt}</button>
        {:else}
          <span class="grow">{item.name}{#if item.identifier === app.selection} <span class="badge theme">{text.current}</span>{/if}</span>
          <button type="button" class="button" onclick={() => open(item)}>{text.open}</button>
          <button type="button" class="button" onclick={() => { editing = item.identifier; draft = item.name; }}>{text.rename}</button>
          <button type="button" class="button" onclick={() => duplicate(item)}>{text.duplicate}</button>
          <button type="button" class="button reject" onclick={() => (deleting = item.identifier)}>{text.delete}</button>
        {/if}
      </li>
    {/each}
  </ul>
  <div class="row">
    <button type="button" class="button" onclick={createEmpty}>{text.newEmpty}</button>
  </div>
</div>

<style>
  ul {
    margin: 0;
    padding: 0;
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }

  li {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(2 * var(--pixel));
    padding: calc(3 * var(--pixel)) calc(4 * var(--pixel));
    background: var(--shade-light);
    box-shadow: var(--bevel-raised);
  }

  li.current {
    background: var(--shade-lighter);
  }

  .grow {
    flex: 1;
    min-width: 0;
  }
</style>
