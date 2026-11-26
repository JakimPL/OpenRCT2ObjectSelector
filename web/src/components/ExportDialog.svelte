<script lang="ts">
  import { onMount } from "svelte";

  import { api } from "../lib/api";
  import { app } from "../lib/app.svelte";
  import { outcomeNames, text } from "../lib/messages";
  import type { ExportOptions, ExportResult, KeptPassive, NewRides, Outcome, ParkItem, UnusedUndecided, UsedUndecided } from "../lib/types";
  import Icon from "./Icon.svelte";
  import OptionGroup from "./OptionGroup.svelte";

  interface Props {
    selection: number;
  }

  let { selection }: Props = $props();
  const PREVIEW_DELAY = 300;
  const NAMES_SHOWN = 40;
  const DEFAULT_PARK = "landscape/empty.park";
  const OUTCOMES: Outcome[] = [
    "added",
    "replaced",
    "removed",
    "made_passive",
    "made_buildable",
    "conflict",
    "protected",
    "not_replaced",
    "over_limit",
  ];
  const TROUBLE = new Set<Outcome>(["conflict", "over_limit"]);
  const NEW_RIDES: NewRides[] = ["available", "research"];
  const UNUSED: UnusedUndecided[] = ["keep", "remove"];
  const USED: UsedUndecided[] = ["leave", "passive"];
  const PASSIVE: KeptPassive[] = ["leave", "buildable"];

  let dialog: HTMLDialogElement;
  let parks = $state<ParkItem[]>([]);
  let park = $state("");
  let name = $state(app.selections.find((item) => item.identifier === app.selection)?.name ?? text.defaultParkName);
  let options = $state<ExportOptions>({
    new_rides: "available",
    unused_undecided: "keep",
    used_undecided: "leave",
    kept_passive: "leave",
  });
  let overwrite = $state(false);
  let busy = $state(false);
  let preview = $state<ExportResult | null>(null);
  let written = $state<ExportResult | null>(null);
  let failure = $state<string | null>(null);

  let folders = $derived([...new Set(parks.map((item) => item.folder))]);
  let shown = $derived(written ?? preview);
  let rows = $derived(OUTCOMES.filter((outcome) => shown?.outcomes[outcome]?.length));
  let noRoom = $derived((preview?.outcomes.over_limit?.length ?? 0) > 0);
  let blocked = $derived(busy || !park || !name.trim() || noRoom || ((preview?.exists ?? false) && !overwrite));

  onMount(() => {
    dialog.showModal();
    void app.guard(async () => {
      parks = await api.parks();
      park = parks.find((item) => item.identifier.toLowerCase() === DEFAULT_PARK)?.identifier ?? parks[0]?.identifier ?? "";
    });
  });

  $effect(() => {
    const request = { name, park, overwrite: false, dry_run: true, ...options };
    if (!request.park || !request.name.trim()) return;
    const timer = setTimeout(() => {
      void (async () => {
        try {
          const result = await api.exportPark(selection, request);
          preview = result;
          written = null;
          failure = null;
        } catch (error) {
          preview = null;
          failure = error instanceof Error ? error.message : text.errorPrefix;
        }
      })();
    }, PREVIEW_DELAY);
    return () => clearTimeout(timer);
  });

  function close(): void {
    dialog.close();
    app.exportOpen = false;
  }

  async function exportPark(): Promise<void> {
    busy = true;
    failure = null;
    try {
      written = await api.exportPark(selection, { name, park, overwrite, dry_run: false, ...options });
    } catch (error) {
      failure = error instanceof Error ? error.message : text.errorPrefix;
    } finally {
      busy = false;
    }
  }
</script>

<dialog bind:this={dialog} class="window scheme-green" aria-labelledby="export-title" onclose={() => (app.exportOpen = false)}>
  <div class="window-caption">
    <h1 id="export-title" class="window-title">{text.exportTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={close}>✕</button>
  </div>
  <div class="window-page body">
    {#if parks.length === 0}<p class="notice bad">{text.noTemplates}</p>{/if}
    <div class="fields">
      <label>
        {text.startFrom}
        <select class="field" bind:value={park}>
          {#each folders as folder (folder)}
            <optgroup label={text.parkFolders[folder] ?? folder}>
              {#each parks.filter((item) => item.folder === folder) as item (item.identifier)}
                <option value={item.identifier}>{item.name}</option>
              {/each}
            </optgroup>
          {/each}
        </select>
      </label>
      <label>{text.landscapeName}<input class="field" type="text" bind:value={name} /></label>
    </div>
    <span class="faint">{text.exportHint}</span>
    <div class="options">
      <OptionGroup title={text.newRidesTitle} options={text.newRidesOptions} order={NEW_RIDES} value={options.new_rides} onChange={(value) => (options.new_rides = value)} />
      <OptionGroup title={text.unusedTitle} options={text.unusedOptions} order={UNUSED} value={options.unused_undecided} onChange={(value) => (options.unused_undecided = value)} />
      <OptionGroup title={text.usedTitle} options={text.usedOptions} order={USED} value={options.used_undecided} onChange={(value) => (options.used_undecided = value)} />
      <OptionGroup title={text.keptPassiveTitle} options={text.keptPassiveOptions} order={PASSIVE} value={options.kept_passive} onChange={(value) => (options.kept_passive = value)} />
    </div>
    <section class="preview" aria-label={text.preview} aria-live="polite">
      <h2>{written ? text.exportDone : text.preview}</h2>
      {#if shown}
        <span>{written ? text.exportedTo(shown.path) : text.exportWillWrite(shown.path)}</span>
        {#if rows.length === 0}<span class="faint">{text.nothingChanges}</span>{/if}
        {#each rows as outcome (outcome)}
          {@const names = shown.outcomes[outcome] ?? []}
          <details class:bad={TROUBLE.has(outcome)}>
            <summary>{text.counted(outcomeNames[outcome][0], names.length)} <span class="faint">{outcomeNames[outcome][1]}</span></summary>
            <p>{names.slice(0, NAMES_SHOWN).join(", ")}{names.length > NAMES_SHOWN ? text.andMore(names.length - NAMES_SHOWN) : ""}</p>
          </details>
        {/each}
        <span class="faint">{text.exportUntouched(shown.already_present, shown.skipped)}</span>
        {#if !shown.rides_exact}<p class="notice bad">{text.ridesNotExact}</p>{/if}
      {:else if !failure}
        <span class="faint">{text.loading}</span>
      {/if}
    </section>
    {#if preview?.exists && !written}
      <label class="check"><input type="checkbox" bind:checked={overwrite} />{text.replaceExisting}</label>
    {/if}
    {#if failure}<p class="notice bad" role="alert">{failure}</p>{/if}
    <div class="foot">
      <button type="button" class="button" onclick={close}>{written ? text.close : text.cancel}</button>
      <button type="button" class="button primary" disabled={blocked} onclick={exportPark}>
        <Icon name="download" />{busy ? text.exporting : text.exportLandscape}
      </button>
    </div>
  </div>
</dialog>

<style>
  dialog {
    width: min(920px, calc(100vw - 32px));
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: calc(5 * var(--pixel));
    padding: calc(6 * var(--pixel));
    max-height: 86vh;
    overflow-y: auto;
  }

  .fields,
  .options {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: calc(4 * var(--pixel)) calc(6 * var(--pixel));
  }

  .fields label {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }

  .preview {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
    padding: calc(3 * var(--pixel)) calc(4 * var(--pixel));
    background: var(--shade-mid-light);
    box-shadow: var(--bevel-inset);
  }

  h2 {
    margin: 0;
    font: inherit;
    color: var(--shade-bright);
  }

  summary {
    cursor: pointer;
  }

  details p {
    margin: calc(1 * var(--pixel)) 0 calc(2 * var(--pixel)) calc(8 * var(--pixel));
    font-family: var(--font-detail);
  }

  details.bad summary {
    padding: 0 calc(2 * var(--pixel));
    color: var(--paper);
    background: var(--reject);
  }

  .check {
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
    cursor: pointer;
  }

  .foot {
    display: flex;
    justify-content: flex-end;
    gap: calc(3 * var(--pixel));
  }
</style>
