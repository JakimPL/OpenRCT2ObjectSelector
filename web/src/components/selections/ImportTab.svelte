<script lang="ts">
  import { onMount } from "svelte";

  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import type { ImportResult, MissingMembers, ParkItem, PassiveObjects, Take } from "../../lib/types";
  import OptionGroup from "../OptionGroup.svelte";

  interface Props {
    onDone: () => void;
  }

  let { onDone }: Props = $props();
  const MISSING: MissingMembers[] = ["reject", "theme", "undecided"];
  const TAKES: Take[] = ["loaded", "in_use"];
  const PASSIVE: PassiveObjects[] = ["undecided", "keep"];
  const PARK_SUFFIX = /\.park$/i;

  let parks = $state<ParkItem[]>([]);
  let park = $state("");
  let name = $state("");
  let missing = $state<MissingMembers>("reject");
  let take = $state<Take>("loaded");
  let passive = $state<PassiveObjects>("undecided");
  let busy = $state(false);
  let result = $state<ImportResult | null>(null);

  let folders = $derived([...new Set(parks.map((item) => item.folder))]);

  onMount(() => {
    void app.guard(async () => {
      parks = await api.parks();
      const first = parks[0];
      if (first) choosePark(first.identifier);
    });
  });

  function choosePark(identifier: string): void {
    park = identifier;
    const item = parks.find((candidate) => candidate.identifier === identifier);
    if (item) name = item.name.replace(PARK_SUFFIX, "");
  }

  async function importPark(): Promise<void> {
    busy = true;
    await app.save(async () => {
      result = await api.importSelection(name.trim(), park, { missing_members: missing, take, passive_objects: passive });
      await app.reloadSelections();
      await app.choose(result.selection.identifier);
    });
    busy = false;
  }
</script>

<div class="stack">
  {#if parks.length === 0}
    <p class="notice bad">{text.noParks}</p>
  {:else}
    <label class="field-label">
      {text.park}
      <select class="field" value={park} onchange={(event) => choosePark(event.currentTarget.value)}>
        {#each folders as folder (folder)}
          <optgroup label={folder}>
            {#each parks.filter((item) => item.folder === folder) as item (item.identifier)}
              <option value={item.identifier}>{item.name}</option>
            {/each}
          </optgroup>
        {/each}
      </select>
    </label>
    <span class="faint">{text.parksHint}</span>
    <label class="field-label">{text.name}<input class="field" bind:value={name} /></label>
    <OptionGroup title={text.takeTitle} options={text.takeOptions} order={TAKES} value={take} onChange={(value) => (take = value)} />
    <OptionGroup title={text.passiveTitle} options={text.passiveOptions} order={PASSIVE} value={passive} onChange={(value) => (passive = value)} />
    <OptionGroup title={text.missingTitle} options={text.missingOptions} order={MISSING} value={missing} onChange={(value) => (missing = value)} />
    {#if result}
      {@const report = result.report}
      <p class="notice" role="status">
        {text.importReport(report.kept_themes, report.kept_objects, report.inherited_objects, report.missing_members)}
      </p>
      <p class="notice" role="status">{text.parkFacts(report.in_use, report.passive, report.skipped_unused)}</p>
      {#if !report.rides_exact}<p class="notice bad">{text.ridesNotExact}</p>{/if}
      {#if report.unknown.length}
        <p class="notice bad">{text.unknownObjects(report.unknown.length)} {report.unknown.join(", ")}</p>
      {/if}
    {/if}
    <div class="row end">
      {#if result}<button type="button" class="button" onclick={onDone}>{text.close}</button>{/if}
      <button type="button" class="button primary" disabled={busy || !park || !name.trim()} onclick={importPark}>
        {busy ? text.importing : text.importButton}
      </button>
    </div>
  {/if}
</div>
