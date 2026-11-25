<script lang="ts">
  import { onMount } from "svelte";

  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import type { ImportResult, MissingMembers, ParkItem } from "../../lib/types";

  interface Props {
    onDone: () => void;
  }

  let { onDone }: Props = $props();
  const OPTIONS: MissingMembers[] = ["reject", "theme", "undecided"];
  const PARK_SUFFIX = /\.park$/i;

  let parks = $state<ParkItem[]>([]);
  let park = $state("");
  let name = $state("");
  let missing = $state<MissingMembers>("reject");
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
      result = await api.importSelection(name.trim(), park, missing);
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
    <fieldset class="group">
      <legend>{text.missingTitle}</legend>
      {#each OPTIONS as option (option)}
        <label class="option" class:chosen={missing === option}>
          <input type="radio" name="missing" value={option} bind:group={missing} />
          <span>
            <span>{text.missingOptions[option][0]}</span>
            <span class="faint">{text.missingOptions[option][1]}</span>
          </span>
        </label>
      {/each}
    </fieldset>
    {#if result}
      {@const report = result.report}
      <p class="notice" role="status">
        {text.importReport(report.kept_themes, report.kept_objects, report.inherited_objects, report.missing_members)}
      </p>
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

<style>
  fieldset {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }

  .option {
    display: flex;
    align-items: flex-start;
    gap: calc(4 * var(--pixel));
    padding: calc(3 * var(--pixel)) calc(4 * var(--pixel));
    cursor: pointer;
  }

  .option:hover,
  .option.chosen {
    background: var(--shade-lighter);
  }

  .option.chosen {
    box-shadow: inset 0 0 0 var(--pixel) var(--shade-mid-dark);
  }

  .option input {
    margin-top: calc(1 * var(--pixel));
  }

  .option > span {
    display: flex;
    flex-direction: column;
  }
</style>
