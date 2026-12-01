<script lang="ts">
  import { issueLabels, text } from "../../lib/messages";
  import type { ObjectCard } from "../../lib/types";
  import Sprite from "../Sprite.svelte";
  import { ringClass, type Flash } from "./decisions";

  interface Props {
    card: ObjectCard;
    index: number;
    focused: boolean;
    flash: Flash | null;
    /** Whether a theme of yours is being built here, so members get a purple border. */
    building: boolean;
    member: boolean;
    /** Whether a Ctrl+click held right now would add or remove this card. */
    candidate: boolean;
    onFocus: () => void;
    /** A Ctrl+click on the picture, which adds or removes the card from the theme being built. */
    onPick: (event: MouseEvent) => void;
    onHover: (inside: boolean) => void;
    onKeep: () => void;
    onReject: () => void;
    onMenu: (event: MouseEvent) => void;
  }

  let { card, index, focused, flash, building, member, candidate, onFocus, onPick, onHover, onKeep, onReject, onMenu }: Props = $props();

  function click(event: MouseEvent): void {
    if (event.ctrlKey || event.metaKey) onPick(event);
    else onFocus();
  }
  let fromTheme = $derived(card.origin === "theme" && card.state !== "undecided");
</script>

<article
  id="card-{index}"
  class="tile {ringClass(card)} {flash ? `flash-${flash}` : ''}"
  class:focused
  class:dimmed={card.state === "reject" && !focused}
  class:member={building && member}
  class:candidate
  oncontextmenu={onMenu}
  onpointerenter={() => onHover(true)}
  onpointerleave={() => onHover(false)}
>
  <button type="button" class="bed picture" aria-label={card.name} onclick={click}>
    <Sprite source={card.thumbnail} width={156} height={116} maximumScale={2} />
  </button>
  <span class="name">{card.name}</span>
  {#if card.caption}<span class="caption faint">{card.caption}</span>{/if}
  <div class="badges">
    {#if card.colors > 1}<span class="badge colors">{text.colors(card.colors)}</span>{/if}
    {#if card.files > 1}<span class="badge">{text.files(card.files)}</span>{/if}
    {#each card.issues.slice(0, 1) as issue (issue)}<span class="badge issue">{issueLabels[issue]}</span>{/each}
    {#if fromTheme}<span class="badge theme">{card.state === "keep" ? text.keptByTheme : text.rejectedByTheme}</span>{/if}
  </div>
  <div class="actions">
    <button type="button" class="button keep" class:on={card.own === "keep"} aria-pressed={card.own === "keep"} onclick={onKeep}>{text.keep}</button>
    <button type="button" class="button reject" class:on={card.own === "reject"} aria-pressed={card.own === "reject"} onclick={onReject}>{text.reject}</button>
  </div>
</article>

<style>
  article {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
    padding: calc(3 * var(--pixel));
    background: var(--shade-light);
    box-shadow: var(--bevel-raised);
  }

  article.focused {
    box-shadow:
      var(--bevel-raised),
      0 0 0 var(--pixel) var(--ink),
      0 0 0 calc(3 * var(--pixel)) var(--attention);
  }

  /* The theme border sits outside the tile, so it combines with the decision ring drawn inside it. */
  article::after {
    content: "";
    position: absolute;
    inset: calc(-3 * var(--pixel));
    border: calc(2 * var(--pixel)) solid transparent;
    pointer-events: none;
  }

  article.member::after {
    border-color: var(--member);
    box-shadow:
      0 0 0 1px var(--ink),
      inset 0 0 0 1px var(--ink);
  }

  /* A focused member keeps both marks in the focus band: ink, then the theme's purple, then the focus yellow. */
  article.member.focused {
    box-shadow:
      var(--bevel-raised),
      0 0 0 var(--pixel) var(--ink),
      0 0 0 calc(2 * var(--pixel)) var(--member),
      0 0 0 calc(3 * var(--pixel)) var(--attention);
  }

  article.member.focused::after {
    border-color: transparent;
    box-shadow: none;
  }

  article.candidate::after {
    border: calc(2 * var(--pixel)) dashed var(--member);
    box-shadow: none;
  }

  article.member.candidate::after {
    border-color: var(--member) transparent;
  }

  article.dimmed .picture {
    opacity: 0.45;
  }

  .picture {
    height: 124px;
    border: 0;
    padding: 0;
  }

  .name {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: calc(2 * var(--text-line));
  }

  .caption {
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
    text-transform: capitalize;
  }

  .badges {
    display: flex;
    flex-wrap: wrap;
    gap: calc(2 * var(--pixel));
    margin-top: auto;
  }

  .actions {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: calc(2 * var(--pixel));
  }

  .actions .button {
    padding-inline: calc(2 * var(--pixel));
  }
</style>
