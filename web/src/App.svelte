<script lang="ts">
  import { onMount } from "svelte";

  import AboutDialog from "./components/AboutDialog.svelte";
  import ErrorNotice from "./components/ErrorNotice.svelte";
  import ExportDialog from "./components/ExportDialog.svelte";
  import ExportedDialog from "./components/ExportedDialog.svelte";
  import Header from "./components/Header.svelte";
  import HelpDialog from "./components/HelpDialog.svelte";
  import OptionsDialog from "./components/OptionsDialog.svelte";
  import RemovalDialog from "./components/RemovalDialog.svelte";
  import StatusBar from "./components/StatusBar.svelte";
  import Toast from "./components/Toast.svelte";
  import SelectionsDialog from "./components/selections/SelectionsDialog.svelte";
  import DeleteThemeDialog from "./components/themes/DeleteThemeDialog.svelte";
  import ColorsView from "./components/colors/ColorsView.svelte";
  import DeletePaletteDialog from "./components/colors/DeletePaletteDialog.svelte";
  import ObjectsView from "./components/objects/ObjectsView.svelte";
  import ThemesView from "./components/themes/ThemesView.svelte";
  import { app } from "./lib/app.svelte";
  import { text } from "./lib/messages";

  const OBJECT_SCOPES = ["objects", "rides"] as const;
  const TYPING_TARGETS = new Set(["INPUT", "SELECT", "TEXTAREA"]);

  onMount(() => {
    void app.start();
  });

  /** ``?`` opens the help from anywhere outside a text field and a dialog. */
  function onKey(event: KeyboardEvent): void {
    const target = event.target as HTMLElement;
    if (event.key !== "?" || TYPING_TARGETS.has(target.tagName) || app.dialogOpen) return;
    event.preventDefault();
    app.helpOpen = true;
  }
</script>

<svelte:window onkeydown={onKey} />

<div class="shell">
  <Header />
  {#if app.selection !== null}
    {#if app.visited.includes("themes")}
      <div class="page" class:shown={app.view === "themes"}>
        <ThemesView selection={app.selection} active={app.view === "themes"} />
      </div>
    {/if}
    {#each OBJECT_SCOPES as scope (scope)}
      {#if app.visited.includes(scope)}
        <div class="page" class:shown={app.view === scope}>
          <ObjectsView selection={app.selection} {scope} active={app.view === scope} />
        </div>
      {/if}
    {/each}
    {#if app.visited.includes("colors")}
      <div class="page" class:shown={app.view === "colors"}>
        <ColorsView selection={app.selection} active={app.view === "colors"} />
      </div>
    {/if}
  {:else}
    <p class="empty outlined">{text.loading}</p>
  {/if}
  <StatusBar />
  <Toast />
  <ErrorNotice />
  {#if app.selectionsOpen}
    <SelectionsDialog />
  {/if}
  {#if app.exportOpen && app.selection !== null}
    <ExportDialog selection={app.selection} />
  {/if}
  {#if app.exported !== null}
    <ExportedDialog result={app.exported} />
  {/if}
  {#if app.helpOpen}
    <HelpDialog />
  {/if}
  {#if app.optionsOpen}
    <OptionsDialog />
  {/if}
  {#if app.aboutOpen}
    <AboutDialog />
  {/if}
  {#if app.removal}
    <RemovalDialog pending={app.removal} />
  {/if}
  {#if app.themeDeletion}
    <DeleteThemeDialog pending={app.themeDeletion} />
  {/if}
  {#if app.paletteDeletion}
    <DeletePaletteDialog pending={app.paletteDeletion} />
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

  .page {
    display: none;
  }

  .page.shown {
    flex: 1;
    min-height: 0;
    display: flex;
  }
</style>
