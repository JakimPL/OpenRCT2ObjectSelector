<script lang="ts">
  import { app } from "../lib/app.svelte";
  import { text } from "../lib/messages";
</script>

<div class="region" role="status" aria-live="polite">
  {#if app.toast}
    {#key app.toast}
      <div class="toast scheme-yellow raised">
        <span>{app.toast.message}</span>
        {#if app.toast.undo}
          <button type="button" class="button" onclick={() => void app.undoLast()}>{text.undo}<kbd>Z</kbd></button>
        {/if}
        <button type="button" class="button dismiss" aria-label={text.dismiss} onclick={() => (app.toast = null)}>✕</button>
      </div>
    {/key}
  {/if}
</div>

<style>
  .region {
    position: fixed;
    left: 50%;
    bottom: calc(26 * var(--pixel));
    transform: translateX(-50%);
    z-index: 20;
    pointer-events: none;
  }

  .toast {
    display: flex;
    align-items: center;
    gap: calc(5 * var(--pixel));
    padding: calc(3 * var(--pixel)) calc(3 * var(--pixel)) calc(3 * var(--pixel)) calc(6 * var(--pixel));
    box-shadow:
      var(--bevel-raised),
      calc(2 * var(--pixel)) calc(2 * var(--pixel)) 0 var(--backdrop);
    pointer-events: auto;
    animation: rise 180ms steps(3, end);
    max-width: min(720px, calc(100vw - 32px));
  }

  .dismiss {
    padding-inline: calc(3 * var(--pixel));
  }

  @keyframes rise {
    from {
      transform: translateY(calc(6 * var(--pixel)));
    }
  }
</style>
