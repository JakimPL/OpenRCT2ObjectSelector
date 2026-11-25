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
    <fieldset>
      <legend>{text.missingTitle}</legend>
      {#each OPTIONS as option (option)}
        <label class="option" class:chosen={missing === option}>
          <input type="radio" name="missing" value={option} bind:group={missing} />
          <span>
            <span class="option-title">{text.missingOptions[option][0]}</span>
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
    margin: 0;
    padding: 0;
    border: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  legend {
    margin-bottom: 8px;
    color: var(--muted);
  }

  .option {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 10px 12px;
    background: var(--raised);
    border: 1px solid var(--border);
    border-radius: 10px;
    cursor: pointer;
    transition: border-color 120ms ease;
  }

  .option:hover {
    border-color: #47505e;
  }

  .option.chosen {
    border-color: var(--accent);
  }

  .option input {
    margin-top: 3px;
    accent-color: var(--accent);
  }

  .option > span {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .option-title {
    font-weight: 600;
  }
</style>
