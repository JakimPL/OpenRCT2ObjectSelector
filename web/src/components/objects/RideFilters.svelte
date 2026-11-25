<script lang="ts">
  import { categoryNames, text } from "../../lib/messages";
  import type { ObjectQuery, RideCategory, RideFacets } from "../../lib/types";

  interface Props {
    query: ObjectQuery;
    facets: RideFacets;
    onChange: (change: Partial<ObjectQuery>) => void;
  }

  let { query, facets, onChange }: Props = $props();

  let total = $derived(facets.categories.reduce((sum, item) => sum + item.objects, 0));
  let rideTypes = $derived(facets.ride_types.filter((item) => query.category === null || item.category === query.category));

  function chooseCategory(category: RideCategory | null): void {
    const kept = facets.ride_types.find((item) => item.identifier === query.ride_type);
    const fits = category === null || kept?.category === category;
    onChange({ category, ride_type: fits ? query.ride_type : null });
  }
</script>

{#if query.listing === "ride"}
  <div class="tabs" role="tablist" aria-label={text.rideCategories}>
    <button type="button" role="tab" class="tab" aria-selected={query.category === null} onclick={() => chooseCategory(null)}>
      {text.counted(text.allRides, total)}
    </button>
    {#each facets.categories as item (item.category)}
      <button type="button" role="tab" class="tab" aria-selected={query.category === item.category} onclick={() => chooseCategory(item.category)}>
        {text.counted(categoryNames[item.category], item.objects)}
      </button>
    {/each}
  </div>
  <div class="toolbar ride-bar">
    <label class="pick">
      {text.rideType}
      <select class="field" value={query.ride_type ?? ""} onchange={(event) => onChange({ ride_type: event.currentTarget.value || null })}>
        <option value="">{text.anyRideType}</option>
        {#each rideTypes as item (item.identifier)}
          <option value={item.identifier}>{text.counted(item.name, item.objects)}</option>
        {/each}
      </select>
    </label>
    <button type="button" class="chip" aria-pressed={query.group_by_ride_type} onclick={() => onChange({ group_by_ride_type: !query.group_by_ride_type })}>
      {text.groupByRideType}
    </button>
  </div>
{:else if query.listing === "shop"}
  <div class="toolbar ride-bar">
    <label class="pick">
      {text.sells}
      <select class="field" value={query.sells ?? ""} onchange={(event) => onChange({ sells: event.currentTarget.value || null })}>
        <option value="">{text.anything}</option>
        {#each facets.shop_items as item (item.identifier)}
          <option value={item.identifier}>{text.counted(item.name, item.objects)}</option>
        {/each}
      </select>
    </label>
    <button type="button" class="chip" aria-pressed={query.group_by_ride_type} onclick={() => onChange({ group_by_ride_type: !query.group_by_ride_type })}>
      {text.groupByStallType}
    </button>
  </div>
{/if}

<style>
  .tabs {
    padding-left: calc(4 * var(--pixel));
  }

  .ride-bar {
    padding-top: calc(4 * var(--pixel));
  }

  .pick {
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  option {
    text-transform: capitalize;
  }
</style>
