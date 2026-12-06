<script lang="ts">
  import { issueLabels, text } from "../../lib/messages";
  import type { ObjectCard } from "../../lib/types";
  import Sprite from "../Sprite.svelte";
  import { ringClass, type Flash } from "./decisions";

  interface Props {
    card: ObjectCard;
    index: number;
    /** Whether this is the current card, the one the side panel shows and plain keys act on. */
    cursor: boolean;
    /** Whether the card is marked for an action on every marked card. */
    marked: boolean;
    /** Whether a Shift+click held right now would mark this card. */
    wouldMark: boolean;
    flash: Flash | null;
    /** Whether a theme of yours is being built here, so members get a purple border. */
    building: boolean;
    member: boolean;
    /** Whether a Ctrl+click held right now would add or remove this card. */
    candidate: boolean;
    onFocus: () => void;
    /** A Ctrl+click on the picture, which adds or removes the card from the theme being built. */
    onPick: (event: MouseEvent) => void;
    /** A click on the card's box, or a Shift+click on its picture, which marks it or a run of cards. */
    onMark: (event: MouseEvent) => void;
    onHover: (inside: boolean) => void;
    onKeep: () => void;
    onReject: () => void;
    onMenu: (event: MouseEvent) => void;
  }

  let { card, index, cursor, marked, wouldMark, flash, building, member, candidate, onFocus, onPick, onMark, onHover, onKeep, onReject, onMenu }: Props =
    $props();

  function click(event: MouseEvent): void {
    if (event.ctrlKey || event.metaKey) onPick(event);
    else if (event.shiftKey) onMark(event);
    else onFocus();
  }

  /** Keeps Shift+click from selecting the text between two cards. */
  function press(event: MouseEvent): void {
    if (event.shiftKey) event.preventDefault();
  }
  let fromTheme = $derived(card.origin === "theme" && card.state !== "undecided");
</script>

<article
  id="card-{index}"
  class="tile {ringClass(card)} {flash ? `flash-${flash}` : ''}"
  class:cursor
  class:marked
  class:would-mark={wouldMark}
  class:dimmed={card.state === "reject" && !cursor}
  class:member={building && member}
  class:candidate
  oncontextmenu={onMenu}
  onpointerenter={() => onHover(true)}
  onpointerleave={() => onHover(false)}
>
  <button type="button" class="box" role="checkbox" aria-checked={marked} aria-label={text.markCard(card.name)} onmousedown={press} onclick={onMark}></button>
  <button type="button" class="bed picture" aria-label={card.name} onmousedown={press} onclick={click}>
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

  /* Yellow means "you are working on this": a solid frame for a marked card, a dotted line for the current one. */
  article.marked {
    box-shadow:
      var(--bevel-raised),
      0 0 0 var(--pixel) var(--ink),
      0 0 0 calc(3 * var(--pixel)) var(--attention);
  }

  article.cursor .picture {
    outline: var(--pixel) dotted var(--attention);
    outline-offset: calc(-3 * var(--pixel));
  }

  /* What a Shift+click would mark is dashed, as a dashed purple frame is what a Ctrl+click would add. */
  article.would-mark::before {
    content: "";
    position: absolute;
    inset: calc(-3 * var(--pixel));
    z-index: 1;
    border: calc(2 * var(--pixel)) dashed var(--attention);
    pointer-events: none;
  }

  article.member.would-mark::before {
    border-width: var(--pixel);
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

  /* A marked member keeps both frames in one band: ink, then the theme's purple, then the yellow. */
  article.member.marked {
    box-shadow:
      var(--bevel-raised),
      0 0 0 var(--pixel) var(--ink),
      0 0 0 calc(2 * var(--pixel)) var(--member),
      0 0 0 calc(3 * var(--pixel)) var(--attention);
  }

  article.member.marked::after {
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

  /* The box shows only while the card is pointed at or focused, so the frame alone tells which cards are marked. */
  .box {
    position: absolute;
    top: calc(5 * var(--pixel));
    left: calc(5 * var(--pixel));
    z-index: 1;
    width: calc(10 * var(--pixel));
    height: calc(10 * var(--pixel));
    padding: 0;
    border: 0;
    display: grid;
    place-items: center;
    font-size: calc(10 * var(--pixel));
    line-height: 1;
    color: var(--paper);
    background: var(--shade-mid-light);
    box-shadow:
      inset var(--pixel) var(--pixel) 0 var(--shade-dark),
      inset calc(-1 * var(--pixel)) calc(-1 * var(--pixel)) 0 var(--shade-lighter),
      0 0 0 var(--pixel) var(--ink);
    visibility: hidden;
  }

  article:hover .box,
  article:focus-within .box {
    visibility: visible;
  }

  .box[aria-checked="true"]::after {
    content: "✓";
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
