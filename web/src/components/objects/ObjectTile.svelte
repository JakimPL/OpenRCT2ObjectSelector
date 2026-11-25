<script lang="ts">
  import { issueLabels, text } from "../../lib/messages";
  import type { ObjectCard } from "../../lib/types";
  import Icon from "../Icon.svelte";
  import Sprite from "../Sprite.svelte";
  import { ringClass, type Flash } from "./decisions";

  interface Props {
    card: ObjectCard;
    index: number;
    focused: boolean;
    flash: Flash | null;
    onFocus: () => void;
    onKeep: () => void;
    onReject: () => void;
  }

  let { card, index, focused, flash, onFocus, onKeep, onReject }: Props = $props();
  let fromTheme = $derived(card.origin === "theme" && card.state !== "undecided");
</script>

<article
  id="card-{index}"
  class="tile {ringClass(card)} {flash ? `flash-${flash}` : ''}"
  class:focused
  class:dimmed={card.state === "reject" && !focused}
>
  <button type="button" class="bed picture" aria-label={card.name} onclick={onFocus}>
    <Sprite source={card.thumbnail} width={140} height={112} maximumScale={2} />
  </button>
  <div class="body">
    <span class="name">{card.name}</span>
    <div class="badges">
      {#if card.colors > 1}<span class="badge colors">{text.colors(card.colors)}</span>{/if}
      {#if card.files > 1}<span class="badge">{text.files(card.files)}</span>{/if}
      {#each card.issues.slice(0, 1) as issue (issue)}<span class="badge issue">{issueLabels[issue]}</span>{/each}
      {#if fromTheme}<span class="badge theme">{card.state === "keep" ? text.keptByTheme : text.rejectedByTheme}</span>{/if}
    </div>
  </div>
  <div class="actions">
    <button type="button" class="button keep" class:on={card.own === "keep"} aria-pressed={card.own === "keep"} onclick={onKeep}><Icon name="check" />{text.keep}</button>
    <button type="button" class="button reject" class:on={card.own === "reject"} aria-pressed={card.own === "reject"} onclick={onReject}><Icon name="cross" />{text.reject}</button>
  </div>
</article>

<style>
  article {
    display: flex;
    flex-direction: column;
    background: var(--surface);
    border-radius: 10px;
    border: 1px solid var(--border);
  }

  article.focused {
    outline: 3px solid var(--accent);
    outline-offset: 1px;
  }

  article.dimmed {
    opacity: 0.55;
  }

  .picture {
    height: 120px;
    border: 0;
    border-radius: 8px 8px 0 0;
    padding: 0;
  }

  .body {
    padding: 10px 10px 4px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .name {
    font-weight: 500;
    line-height: 1.3;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: 36px;
  }

  .badges {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
  }

  .actions {
    display: flex;
    gap: 6px;
    padding: 6px 10px 10px;
  }

  .actions .button {
    flex: 1;
    padding: 6px 0;
    min-height: 34px;
    font-size: 13px;
    gap: 5px;
  }
</style>
