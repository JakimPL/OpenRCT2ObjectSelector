<script lang="ts">
  import { onMount } from "svelte";

  import { app } from "../lib/app.svelte";
  import { text } from "../lib/messages";

  type Frame = keyof typeof text.helpLegend;

  const FRAMES: Frame[] = ["marked", "cursor", "wouldMark", "member", "wouldJoin", "own", "fromTheme"];

  let dialog: HTMLDialogElement;

  onMount(() => dialog.showModal());

  function close(): void {
    dialog.close();
  }
</script>

<dialog bind:this={dialog} class="window scheme-grey" aria-labelledby="help-title" onclose={() => (app.helpOpen = false)}>
  <div class="window-caption">
    <h1 id="help-title" class="window-title">{text.helpTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={close}>✕</button>
  </div>
  <div class="window-page scheme-blue body">
    <div class="sections">
      {#each text.helpSections as section (section.title)}
        <fieldset class="group">
          <legend>{section.title}</legend>
          <dl>
            {#each section.rows as [keys, meaning] (meaning)}
              <dt>
                {#each keys as key, index (key)}{#if index > 0}<span class="or">/</span>{/if}<kbd>{key}</kbd>{/each}
              </dt>
              <dd>{meaning}</dd>
            {/each}
          </dl>
        </fieldset>
      {/each}
    </div>
    <fieldset class="group">
      <legend>{text.helpLegendTitle}</legend>
      <ul class="legend">
        {#each FRAMES as frame (frame)}
          <li><span class="sample {frame}" aria-hidden="true"></span>{text.helpLegend[frame]}</li>
        {/each}
      </ul>
    </fieldset>
    <div class="end">
      <button type="button" class="button primary" onclick={close}>{text.done}</button>
    </div>
  </div>
</dialog>

<style>
  dialog {
    width: min(880px, calc(100vw - 32px));
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: calc(5 * var(--pixel));
    padding: calc(6 * var(--pixel));
  }

  .sections {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
    gap: calc(5 * var(--pixel));
  }

  dl {
    display: grid;
    grid-template-columns: fit-content(130px) 1fr;
    gap: calc(3 * var(--pixel)) calc(5 * var(--pixel));
    margin: 0;
  }

  dt kbd {
    display: inline-block;
    white-space: nowrap;
  }

  dd {
    margin: 0;
    font-family: var(--font-reading);
  }

  .or {
    padding: 0 calc(1 * var(--pixel));
  }

  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: calc(3 * var(--pixel)) calc(8 * var(--pixel));
    margin: 0;
    padding: 0;
    list-style: none;
  }

  .legend li {
    display: flex;
    align-items: center;
    gap: calc(3 * var(--pixel));
  }

  /* Small cards drawn with the same frames the grid uses. */
  .sample {
    width: calc(14 * var(--pixel));
    height: calc(10 * var(--pixel));
    margin: calc(3 * var(--pixel));
    background: var(--shade-mid-light);
    box-shadow: var(--bevel-raised);
  }

  .marked {
    box-shadow:
      var(--bevel-raised),
      0 0 0 var(--pixel) var(--ink),
      0 0 0 calc(3 * var(--pixel)) var(--attention);
  }

  .cursor {
    outline: var(--pixel) dotted var(--attention);
    outline-offset: calc(-2 * var(--pixel));
  }

  .wouldMark {
    outline: calc(2 * var(--pixel)) dashed var(--attention);
    outline-offset: calc(2 * var(--pixel));
  }

  .member {
    box-shadow:
      var(--bevel-raised),
      0 0 0 var(--pixel) var(--ink),
      0 0 0 calc(3 * var(--pixel)) var(--member);
  }

  .wouldJoin {
    outline: calc(2 * var(--pixel)) dashed var(--member);
    outline-offset: calc(2 * var(--pixel));
  }

  .own {
    outline: calc(2 * var(--pixel)) solid var(--keep-line);
    outline-offset: calc(-2 * var(--pixel));
  }

  .fromTheme {
    outline: calc(2 * var(--pixel)) dashed var(--keep-line);
    outline-offset: calc(-2 * var(--pixel));
  }

  .end {
    display: flex;
    justify-content: flex-end;
  }
</style>
