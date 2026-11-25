<script lang="ts">
  import { onMount } from "svelte";

  import ExportDialog from "./components/ExportDialog.svelte";
  import Header from "./components/Header.svelte";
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
    <p class="error" role="alert">{text.errorPrefix} {app.error}</p>
  {/if}
  {#if app.selection !== null}
    {#if app.view === "themes"}
      <ThemesView selection={app.selection} />
    {:else}
      <ObjectsView selection={app.selection} />
    {/if}
  {:else}
    <p class="empty">{text.loading}</p>
  {/if}
  <Toast />
  {#if app.selectionsOpen}
    <SelectionsDialog />
  {/if}
  {#if app.exportOpen && app.selection !== null}
    <ExportDialog selection={app.selection} />
  {/if}
</div>

<style>
  .shell {
    height: 100vh;
    display: flex;
    flex-direction: column;
  }

  .error {
    margin: 0;
    padding: 10px 20px;
    background: #2a1f1d;
    color: #f6d0ca;
    border-bottom: 1px solid #5a3530;
  }
</style>
