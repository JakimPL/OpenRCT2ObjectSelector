<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { colorsText, listingOfTries } from "../../lib/messages";
  import { assets } from "../../lib/palette/assets.svelte";
  import type { TryListing } from "../../lib/palette/model";
  import type { ObjectCard, ObjectQuery } from "../../lib/types";

  interface Props {
    selection: number;
  }

  let { selection }: Props = $props();
  const LISTINGS: TryListing[] = ["scenery_small", "scenery_large", "scenery_wall", "ride", "shop", "footpath_surface"];
  const RESULT_COUNT = 8;
  const SEARCH_DELAY = 250;
  const BASE_QUERY: Omit<ObjectQuery, "listing" | "text"> = {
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

  let open = $state(false);
  let listing = $state<TryListing>("scenery_small");
  let search = $state("");
  let results = $state<ObjectCard[]>([]);
  let searched = $state(false);

  $effect(() => {
    if (!open) return;
    const query: ObjectQuery = { ...BASE_QUERY, listing, text: search.trim() };
    const timer = setTimeout(() => {
      void app.guard(async () => {
        results = (await api.objects(selection, query, 0, RESULT_COUNT)).items;
        searched = true;
      });
    }, SEARCH_DELAY);
    return () => clearTimeout(timer);
  });

  async function pick(card: ObjectCard): Promise<void> {
    await assets.tryObject(card.key);
    open = false;
  }
</script>

<div class="try">
  <button type="button" class="button" aria-expanded={open} onclick={() => (open = !open)}>{colorsText.tryObject}</button>
  {#if open}
    <div class="finder raised">
      <div class="row">
        <select class="field" bind:value={listing} aria-label={colorsText.trySearch}>
          {#each LISTINGS as item (item)}
            <option value={item}>{listingOfTries[item]}</option>
          {/each}
        </select>
        <input class="field" type="search" placeholder={colorsText.trySearch} aria-label={colorsText.trySearch} bind:value={search} />
      </div>
      <div class="list">
        {#each results as card (card.key)}
          <button type="button" class="filter" onclick={() => void pick(card)}>{card.name}</button>
        {/each}
        {#if searched && results.length === 0}<span class="faint">{colorsText.tryNone}</span>{/if}
      </div>
    </div>
  {/if}
</div>

<style>
  .try {
    position: relative;
    align-self: center;
  }

  .finder {
    position: absolute;
    z-index: 10;
    top: calc(100% + 2 * var(--pixel));
    left: 0;
    width: calc(170 * var(--pixel));
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
    padding: calc(3 * var(--pixel));
  }

  .row {
    display: flex;
    gap: calc(2 * var(--pixel));
  }

  .row input {
    flex: 1;
  }
</style>
