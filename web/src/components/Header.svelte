<script lang="ts">
  import { app } from "../lib/app.svelte";
  import { colorsText, text } from "../lib/messages";
  import Icon from "./Icon.svelte";

  function pick(event: Event): void {
    void app.choose(Number((event.currentTarget as HTMLSelectElement).value));
  }
</script>

<header>
  <div class="block scheme-blue raised">
    <button type="button" class="brand" title={text.aboutOpen} onclick={() => (app.aboutOpen = true)}>
      <Icon name="logo" size={20} />{text.appName}
    </button>
    <nav class="segmented" aria-label={text.views}>
      <button type="button" aria-current={app.view === "themes" ? "page" : undefined} onclick={() => app.show("themes")}>{text.themes}</button>
      <button type="button" aria-current={app.view === "objects" ? "page" : undefined} onclick={() => app.show("objects")}>{text.objects}</button>
      <button type="button" class="scheme-red" aria-current={app.view === "rides" ? "page" : undefined} onclick={() => app.show("rides")}>{text.rides}</button>
      <button type="button" class="scheme-yellow" aria-current={app.view === "colors" ? "page" : undefined} onclick={() => app.show("colors")}>{colorsText.colors}</button>
    </nav>
  </div>
  <div class="block wide scheme-blue raised">
    <label class="selection">
      {text.selection}
      <select class="field" value={String(app.selection)} onchange={pick}>
        {#each app.selections as item (item.identifier)}
          <option value={String(item.identifier)}>{item.name}</option>
        {/each}
      </select>
    </label>
    <button type="button" class="button" onclick={() => (app.selectionsOpen = true)}>{text.selections}</button>
  </div>
  <div class="spacer"></div>
  <div class="block scheme-grey raised">
    <button type="button" class="button" title={text.helpOpen} onclick={() => (app.helpOpen = true)}>{text.help}</button>
    <button type="button" class="button" onclick={() => (app.optionsOpen = true)}>{text.options}</button>
  </div>
  <div class="block scheme-brown raised">
    <button type="button" class="button" onclick={() => (app.exportOpen = true)}>
      <Icon name="download" />{text.exportLandscape}
    </button>
  </div>
</header>

<style>
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: stretch;
    gap: calc(3 * var(--pixel));
  }

  .block {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(4 * var(--pixel));
    padding: calc(3 * var(--pixel)) calc(4 * var(--pixel));
  }

  .brand {
    display: flex;
    align-items: center;
    gap: calc(3 * var(--pixel));
    padding: 0;
    border: 0;
    background: none;
    color: var(--attention);
    text-shadow: var(--text-outline);
  }

  .brand:hover {
    filter: brightness(1.2);
  }

  .brand:active {
    transform: translateY(var(--pixel));
  }

  .wide {
    flex: 0 1 640px;
    flex-wrap: nowrap;
    min-width: 0;
  }

  .selection {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .selection select {
    flex: 1;
    min-width: 120px;
  }

  .spacer {
    flex: 1;
  }
</style>
