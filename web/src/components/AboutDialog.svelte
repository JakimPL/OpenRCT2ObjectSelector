<script lang="ts">
  import { onMount } from "svelte";

  import { app } from "../lib/app.svelte";
  import { text } from "../lib/messages";
  import { APP_ICON, REPOSITORY_URL } from "../lib/project";

  const repositoryLabel = REPOSITORY_URL.replace(/^https:\/\//, "");

  let dialog: HTMLDialogElement;

  onMount(() => dialog.showModal());
</script>

<dialog bind:this={dialog} class="window scheme-grey" aria-labelledby="about-title" onclose={() => (app.aboutOpen = false)}>
  <div class="window-caption">
    <h1 id="about-title" class="window-title">{text.aboutTitle}</h1>
    <button type="button" class="window-close" aria-label={text.close} onclick={() => dialog.close()}>✕</button>
  </div>
  <div class="window-page scheme-blue body">
    <img class="icon" src={APP_ICON} alt="" />
    <p class="name">{text.aboutName}</p>
    <p>{text.aboutAuthor}</p>
    <a class="link" href={REPOSITORY_URL} target="_blank" rel="noopener noreferrer">{repositoryLabel}</a>
  </div>
</dialog>

<style>
  dialog {
    width: min(560px, calc(100vw - 32px));
  }

  .body {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: calc(3 * var(--pixel));
    padding: calc(10 * var(--pixel)) calc(8 * var(--pixel));
    text-align: center;
  }

  p {
    margin: 0;
  }

  .icon {
    width: calc(48 * var(--pixel));
    height: calc(48 * var(--pixel));
    margin-bottom: calc(4 * var(--pixel));
    image-rendering: pixelated;
  }

  .name {
    color: var(--attention);
    text-shadow: var(--text-outline);
  }

  .link {
    margin-top: calc(6 * var(--pixel));
    color: var(--ink);
    text-decoration: underline dotted;
    text-underline-offset: calc(2 * var(--pixel));
    overflow-wrap: anywhere;
  }

  .link:hover {
    color: var(--attention);
    text-decoration-style: solid;
    text-shadow: var(--text-outline);
  }
</style>
