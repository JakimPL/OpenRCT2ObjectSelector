<script lang="ts">
  import { onMount } from "svelte";

  import ExportDialog from "./components/ExportDialog.svelte";
  import Header from "./components/Header.svelte";
  import OptionsDialog from "./components/OptionsDialog.svelte";
  import StatusBar from "./components/StatusBar.svelte";
  import Toast from "./components/Toast.svelte";
  import SelectionsDialog from "./components/selections/SelectionsDialog.svelte";
  import ObjectsView from "./components/objects/ObjectsView.svelte";
  import ThemesView from "./components/themes/ThemesView.svelte";
  import { app } from "./lib/app.svelte";
  import { text } from "./lib/messages";

  onMount(() => {
    void app.start();
  });
</script>

<div class="shell">
  <Header />
  {#if app.error}
    <p class="error scheme-red raised" role="alert">{text.errorPrefix} {app.error}</p>
  {/if}
  {#if app.selection !== null}
    {#if app.view === "themes"}
      <ThemesView selection={app.selection} />
    {:else}
      {#key app.view}
        <ObjectsView selection={app.selection} scope={app.view} />
      {/key}
    {/if}
  {:else}
    <p class="empty outlined">{text.loading}</p>
  {/if}
  <StatusBar />
  <Toast />
  {#if app.selectionsOpen}
    <SelectionsDialog />
  {/if}
  {#if app.exportOpen && app.selection !== null}
    <ExportDialog selection={app.selection} />
  {/if}
  {#if app.optionsOpen}
    <OptionsDialog />
  {/if}
</div>

<style>
  .shell {
    height: 100vh;
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
    padding: calc(3 * var(--pixel));
  }

  .error {
    margin: 0;
    padding: calc(3 * var(--pixel)) calc(6 * var(--pixel));
  }
</style>
