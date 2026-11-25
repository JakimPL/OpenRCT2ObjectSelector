<script lang="ts">
  import { text, typeNames } from "../../lib/messages";
  import type { ThemeDecision, ObjectType, ThemeCard } from "../../lib/types";
  import Icon from "../Icon.svelte";
  import Sprite from "../Sprite.svelte";
  import type { Flash } from "../objects/decisions";

  interface Props {
    theme: ThemeCard;
    open: boolean;
    flash: Flash | null;
    onOpen: () => void;
    onDecide: (decision: ThemeDecision) => void;
  }

  let { theme, open, flash, onOpen, onDecide }: Props = $props();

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
  class:kept={theme.decision === "keep"}
  class:rejected={theme.decision === "reject"}
>
  <button type="button" class="open-button" onclick={onOpen}>
    <span class="title">
      <span class="icon"><Sprite source={theme.icon} width={36} height={36} maximumScale={1} /></span>
      <span class="names">
        <span class="name">{theme.name}</span>
        <span class="faint">{text.themeObjects(theme.members)} · {contents}</span>
      </span>
    </span>
    <span class="bed strip">
      {#each theme.preview as source (source)}
        <span class="cell"><Sprite {source} width={46} height={76} maximumScale={1} /></span>
      {/each}
    </span>
  </button>
  <div class="badges">
    <span class="badge" class:colors={theme.source === "built_in"}>{theme.source === "built_in" ? text.builtIn : text.custom}</span>
    {#if theme.shared_members > 0}<span class="badge">{text.sharedMembers(theme.shared_members)}</span>{/if}
    {#if theme.members_with_issues > 0}<span class="badge issue">{text.withProblems(theme.members_with_issues)}</span>{/if}
    {#if theme.kept_members > 0 && theme.decision !== "keep"}
      <span class="badge theme">{text.partlyKept(theme.kept_members, theme.members)}</span>
    {/if}
  </div>
  <div class="actions">
    <button type="button" class="button keep" class:on={theme.decision === "keep"} aria-pressed={theme.decision === "keep"} onclick={() => onDecide("keep")}>
      <Icon name="check" />{text.keepTheme}
    </button>
    <button type="button" class="button reject" class:on={theme.decision === "reject"} aria-pressed={theme.decision === "reject"} onclick={() => onDecide("reject")}>
      <Icon name="cross" />{text.reject}
    </button>
  </div>
</article>

<style>
  article {
    display: flex;
    flex-direction: column;
    background: var(--surface);
    border-radius: 12px;
    box-shadow: 0 0 0 1px var(--border);
  }

  article.kept {
    box-shadow: 0 0 0 2px var(--keep-line);
  }

  article.rejected {
    box-shadow: 0 0 0 2px var(--reject-line);
    opacity: 0.6;
  }

  article.open {
    box-shadow: 0 0 0 3px var(--accent);
    opacity: 1;
  }

  .open-button {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 14px 14px 10px;
    background: transparent;
    border: 0;
    text-align: left;
  }

  .title {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
  }

  .icon {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 40px;
    height: 40px;
    flex: none;
    background: var(--raised);
    border-radius: 8px;
  }

  .names {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .name {
    font-weight: 600;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .strip {
    width: 100%;
    height: 84px;
    align-items: flex-end;
    justify-content: space-around;
    padding: 4px;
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
    gap: 6px;
    padding: 0 14px;
  }

  .actions {
    display: flex;
    gap: 6px;
    padding: 10px 14px 14px;
  }

  .actions .button {
    flex: 1;
    font-size: 13px;
  }
</style>
