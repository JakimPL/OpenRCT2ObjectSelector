<script lang="ts">
  import { onMount } from "svelte";

  import { app } from "../lib/app.svelte";
  import { text } from "../lib/messages";
  import { options, type NewThemes } from "../lib/options.svelte";
  import OptionGroup from "./OptionGroup.svelte";

  const NEW_THEMES: NewThemes[] = ["undecided", "keep"];
  const CHOICES: { name: "undoNotices" | "othersChanges"; label: string; hint: string }[] = [
    { name: "undoNotices", label: text.undoNoticesLabel, hint: text.undoNoticesHint },
    { name: "othersChanges", label: text.othersChangesLabel, hint: text.othersChangesHint },
  ];

  let dialog: HTMLDialogElement;

  onMount(() => dialog.showModal());

  function close(): void {
    dialog.close();
  }
</script>

<dialog bind:this={dialog} class="window scheme-grey" aria-labelledby="options-title" onclose={() => (app.optionsOpen = false)}>
  <div class="window-caption">
    <h1 id="options-title" class="window-title">{text.optionsTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={close}>✕</button>
  </div>
  <div class="window-page scheme-blue body">
    <fieldset class="group">
      <legend>{text.noticesTitle}</legend>
      {#each CHOICES as choice (choice.name)}
        <label class="option" class:chosen={options.current[choice.name]}>
          <input
            type="checkbox"
            checked={options.current[choice.name]}
            onchange={(event) => options.set(choice.name, event.currentTarget.checked)}
          />
          <span>
            <span>{choice.label}</span>
            <span class="faint">{choice.hint}</span>
          </span>
        </label>
      {/each}
    </fieldset>
    <OptionGroup
      title={text.newThemesTitle}
      options={text.newThemesOptions}
      order={NEW_THEMES}
      value={options.current.newThemes}
      onChange={(value) => options.set("newThemes", value)}
    />
    <span class="faint">{text.optionsHint}</span>
    <div class="end">
      <button type="button" class="button primary" onclick={close}>{text.done}</button>
    </div>
  </div>
</dialog>

<style>
  dialog {
    width: min(560px, calc(100vw - 32px));
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: calc(5 * var(--pixel));
    padding: calc(6 * var(--pixel));
  }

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

  .option input {
    margin-top: calc(1 * var(--pixel));
  }

  .option > span {
    display: flex;
    flex-direction: column;
  }

  .end {
    display: flex;
    justify-content: flex-end;
  }
</style>
