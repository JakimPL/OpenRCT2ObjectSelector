<script lang="ts">
  import type { Snippet } from "svelte";

  import { text } from "../lib/messages";
  import type { Scheme } from "../lib/schemes";

  interface Props {
    title: string;
    frame: Scheme;
    page: Scheme;
    size: "fill" | "side" | "narrow";
    onClose?: () => void;
    children: Snippet;
  }

  let { title, frame, page, size, onClose, children }: Props = $props();
</script>

<section class="window scheme-{frame} {size}" aria-label={title}>
  <header class="window-caption">
    <h2 class="window-title">{title}</h2>
    {#if onClose}
      <button type="button" class="window-close" aria-label={text.close} onclick={onClose}>✕</button>
    {/if}
  </header>
  <div class="window-page scheme-{page}">
    {@render children()}
  </div>
</section>

<style>
  section {
    min-height: 0;
  }

  .fill {
    flex: 1 1 0;
  }

  .side {
    flex: 0 0 420px;
  }

  .narrow {
    flex: 0 0 340px;
  }

  .window-page {
    display: flex;
    flex-direction: column;
    overflow-y: auto;
  }
</style>
