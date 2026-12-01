<script lang="ts">
  import { sourceLabels, text, typeNames } from "../../lib/messages";
  import type { ThemeDecision, ObjectType, ThemeCard } from "../../lib/types";
  import Sprite from "../Sprite.svelte";
  import type { Flash } from "../objects/decisions";

  interface Props {
    theme: ThemeCard;
    open: boolean;
    flash: Flash | null;
    onOpen: () => void;
    onDecide: (decision: ThemeDecision) => void;
    onMenu: (event: MouseEvent) => void;
    /** Opens a theme of yours on the Objects view, to add or remove its objects. */
    onEdit: () => void;
    /** Takes over a theme made with Object Selector elsewhere as a theme of yours. */
    onAdopt: () => void;
  }

  let { theme, open, flash, onOpen, onDecide, onMenu, onEdit, onAdopt }: Props = $props();

  let contents = $derived(
    Object.entries(theme.type_counts)
      .sort((first, second) => (second[1] ?? 0) - (first[1] ?? 0))
      .slice(0, 2)
      .map(([type]) => typeNames[type as ObjectType].toLowerCase())
      .join(", "),
  );
</script>

<article
  class="tile {flash ? `flash-${flash}` : ''}"
  class:open
  class:ring-own-keep={theme.decision === "keep"}
  class:ring-own-reject={theme.decision === "reject"}
  class:dimmed={theme.decision === "reject" && !open}
  oncontextmenu={onMenu}
>
  <button type="button" class="open-button" onclick={onOpen}>
    <span class="title">
      <span class="bed icon"><Sprite source={theme.icon} width={36} height={36} maximumScale={1} /></span>
      <span class="names">
        <span class="name">{theme.name}</span>
        <span class="summary">{text.themeObjects(theme.members)} · {contents}</span>
      </span>
    </span>
    <span class="bed strip">
      {#each theme.preview as source (source)}
        <span class="cell"><Sprite {source} width={46} height={76} maximumScale={1} /></span>
      {/each}
    </span>
  </button>
  <div class="badges">
    <span class="badge" class:colors={theme.source === "built_in"} class:yours={theme.source === "yours"}>{sourceLabels[theme.source]}</span>
    {#if theme.adoptable}<span class="badge yours">{text.madeWithSelector}</span>{/if}
    {#if theme.shared_members > 0}<span class="badge">{text.sharedMembers(theme.shared_members)}</span>{/if}
    {#if theme.members_with_issues > 0}<span class="badge issue">{text.withProblems(theme.members_with_issues)}</span>{/if}
    {#if theme.kept_members > 0 && theme.decision !== "keep"}
      <span class="badge theme">{text.partlyKept(theme.kept_members, theme.members)}</span>
    {/if}
  </div>
  <div class="actions">
    <button type="button" class="button keep" class:on={theme.decision === "keep"} aria-pressed={theme.decision === "keep"} onclick={() => onDecide("keep")}>{text.keepTheme}</button>
    <button type="button" class="button reject" class:on={theme.decision === "reject"} aria-pressed={theme.decision === "reject"} onclick={() => onDecide("reject")}>{text.reject}</button>
    {#if theme.editable}
      <button type="button" class="button edit" onclick={onEdit}>{text.editObjects}</button>
    {:else if theme.adoptable}
      <button type="button" class="button edit" onclick={onAdopt}>{text.adoptTheme}</button>
    {/if}
  </div>
</article>

<style>
  article {
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
    padding: calc(3 * var(--pixel));
    background: var(--shade-light);
    box-shadow: var(--bevel-raised);
  }

  article.open {
    box-shadow:
      var(--bevel-raised),
      0 0 0 var(--pixel) var(--ink),
      0 0 0 calc(3 * var(--pixel)) var(--attention);
  }

  article.dimmed .strip {
    opacity: 0.45;
  }

  .open-button {
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
    padding: 0;
    color: var(--ink);
    background: transparent;
    border: 0;
    text-align: left;
  }

  .title {
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
    width: 100%;
  }

  .icon {
    width: 44px;
    height: 44px;
    flex: none;
  }

  .names {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }

  .name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .summary {
    font-family: var(--font-detail);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .strip {
    width: 100%;
    height: 88px;
    align-items: flex-end;
    justify-content: space-around;
    padding: calc(2 * var(--pixel));
  }

  .cell {
    display: flex;
    align-items: flex-end;
    justify-content: center;
    width: 48px;
    height: 78px;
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

  .edit {
    grid-column: 1 / -1;
  }
</style>
