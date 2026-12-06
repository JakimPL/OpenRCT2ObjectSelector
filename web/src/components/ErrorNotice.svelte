<script lang="ts">
  import { app } from "../lib/app.svelte";
  import { text } from "../lib/messages";
</script>

<div class="region">
  {#if app.error}
    <p class="message scheme-red raised" role="alert">
      <span>{text.errorPrefix} {app.error}</span>
      <button type="button" class="button dismiss" aria-label={text.dismiss} onclick={() => (app.error = null)}>✕</button>
    </p>
  {/if}
</div>

<style>
  /* Floats over the page, so a message coming or going never moves the views below it. */
  .region {
    position: fixed;
    left: 50%;
    top: calc(30 * var(--pixel));
    transform: translateX(-50%);
    z-index: 20;
    pointer-events: none;
  }

  .message {
    display: flex;
    align-items: center;
    gap: calc(5 * var(--pixel));
    margin: 0;
    padding: calc(3 * var(--pixel)) calc(3 * var(--pixel)) calc(3 * var(--pixel)) calc(6 * var(--pixel));
    max-width: min(720px, calc(100vw - 32px));
    box-shadow:
      var(--bevel-raised),
      calc(2 * var(--pixel)) calc(2 * var(--pixel)) 0 var(--backdrop);
    pointer-events: auto;
  }

  .dismiss {
    padding-inline: calc(3 * var(--pixel));
  }
</style>
