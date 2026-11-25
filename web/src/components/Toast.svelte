<script lang="ts">
  import { app } from "../lib/app.svelte";
  import { text } from "../lib/messages";
  import Icon from "./Icon.svelte";
</script>

<div class="region" role="status" aria-live="polite">
  {#if app.toast}
    {#key app.toast}
      <div class="toast">
        <span>{app.toast.message}</span>
        {#if app.toast.undo}
          <button type="button" class="button quiet undo" onclick={() => void app.undoLast()}><kbd>Z</kbd>{text.undo}</button>
        {/if}
        <button type="button" class="button quiet close" aria-label={text.dismiss} onclick={() => (app.toast = null)}><Icon name="close" /></button>
      </div>
    {/key}
  {/if}
</div>

<style>
  .region {
    position: fixed;
    left: 50%;
    bottom: 24px;
    transform: translateX(-50%);
    z-index: 20;
    pointer-events: none;
  }

  .toast {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 8px 8px 16px;
    background: #2a2f38;
    border: 1px solid #3c4350;
    border-radius: 12px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
    pointer-events: auto;
    animation: rise 180ms ease-out;
    max-width: min(640px, calc(100vw - 32px));
  }

  .undo {
    color: var(--accent);
    font-weight: 600;
    border-color: transparent;
  }

  .close {
    border-color: transparent;
    padding: 8px;
  }

  @keyframes rise {
    from {
      opacity: 0;
      transform: translateY(12px);
    }
  }
</style>
