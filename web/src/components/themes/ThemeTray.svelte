<script lang="ts">
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import { tray, type Pick } from "../../lib/theme-tray.svelte";
  import type { ThemeMember } from "../../lib/types";
  import ContextMenu from "../ContextMenu.svelte";
  import Sprite from "../Sprite.svelte";
  import { menuAt, type OpenMenu } from "../objects/menus";
  import NameEditor from "./NameEditor.svelte";

  interface Props {
    selection: number;
    /** Outlines a member in the grid, or opens it in the object panel when the grid doesn't show it. */
    onShow: (key: string) => void;
  }

  let { selection, onShow }: Props = $props();
  let menu = $state<OpenMenu | null>(null);

  let theme = $derived(tray.theme);
  /** The detail loaded for the open theme; a detail of a theme closed meanwhile is left out. */
  let shown = $derived(tray.detail !== null && theme !== null && tray.detail.theme.key === theme.key ? tray.detail : null);
  let decision = $derived(shown?.theme.decision ?? null);
  let members = $derived(shown?.members ?? []);
  let title = $derived(
    theme === null ? "" : tray.expanded ? text.yourTheme(theme.name) : text.yourThemeFolded(theme.name, theme.members.length),
  );

  function asPick(member: ThemeMember): Pick {
    return { key: member.key, name: member.name, allColors: false };
  }

  function openMemberMenu(event: MouseEvent, member: ThemeMember): void {
    const key = theme?.key;
    if (key === undefined) return;
    menu = menuAt(event, member.name, [
      { label: text.useAsIcon, checked: theme?.icon === member.key, run: () => void tray.setIcon(key, member.key, member.name) },
      { label: text.showInGrid, checked: null, run: () => onShow(member.key) },
      null,
      { label: text.removeFromTheme, checked: null, run: () => void tray.removeMembers(key, [asPick(member)]) },
    ]);
  }

  function closeMenu(): void {
    const trigger = menu?.trigger;
    menu = null;
    trigger?.focus();
  }
</script>

{#if theme !== null}
  <section class="window scheme-brown tray" aria-label={title}>
    <header class="window-caption">
      <h2 class="window-title">{title}</h2>
      <button type="button" class="window-close fold" aria-label={tray.expanded ? text.collapseTray : text.expandTray} title={tray.expanded ? text.collapseTray : text.expandTray} aria-expanded={tray.expanded} onclick={() => tray.toggleExpanded()}>
        {tray.expanded ? "▾" : "▴"}
      </button>
      <button type="button" class="window-close" aria-label={text.closeTray} title={text.closeTray} onclick={() => tray.close()}>✕</button>
    </header>
    {#if tray.expanded}
      <div class="window-page scheme-green page">
        <div class="head">
          {#if tray.naming}
            <NameEditor value={theme.name} label={text.themeName} onSave={(name) => void tray.rename(theme.key, name)} onCancel={() => (tray.naming = false)} />
          {:else}
            <span class="name">{theme.name}</span>
            <button type="button" class="button" aria-label={text.renameTheme} title={text.renameTheme} onclick={() => (tray.naming = true)}>✎</button>
          {/if}
          <span class="count">{text.objectCount(theme.members.length)}</span>
          <span class="decide">
            <button type="button" class="button keep" class:on={decision === "keep"} aria-pressed={decision === "keep"} onclick={() => void tray.decide(selection, "keep")}>{text.keepTheme}</button>
            <button type="button" class="button reject" class:on={decision === "reject"} aria-pressed={decision === "reject"} onclick={() => void tray.decide(selection, "reject")}>{text.reject}</button>
            <button type="button" class="button" onclick={() => app.askThemeDeletion(theme.key, theme.name)}>{text.deleteTheme}</button>
          </span>
        </div>
        <div class="row">
          <span class="tab-icon" title={text.tabIconHint}>
            <span class="bed tab"><Sprite source={theme.icon_url} width={52} height={44} maximumScale={1} /></span>
            <span class="caption">{text.tabIcon}</span>
          </span>
          <div class="strip" role="list" aria-label={text.trayMembers}>
            {#each members as member (member.key)}
              <div class="member" class:icon={member.key === theme.icon} role="listitem">
                <button type="button" class="bed picture" title={member.name} aria-label={member.name} onclick={() => onShow(member.key)} oncontextmenu={(event) => openMemberMenu(event, member)}>
                  <Sprite source={member.thumbnail} width={64} height={64} maximumScale={1} />
                </button>
                <button type="button" class="button remove" aria-label={text.removeFrom(theme.name)} title={text.removeFromTheme} onclick={() => void tray.removeMembers(theme.key, [asPick(member)])}>✕</button>
              </div>
            {:else}
              <span class="faint empty-strip">{text.trayEmpty}</span>
            {/each}
          </div>
        </div>
        {#if shown !== null && decision === null}
          <p class="notice nudge">{text.trayNudge}</p>
        {/if}
        <p class="hints faint">
          {#each text.trayHints as hint (hint)}<span>{hint}</span>{/each}
        </p>
      </div>
    {/if}
  </section>
{/if}
{#if menu}
  <ContextMenu x={menu.x} y={menu.y} label={menu.label} entries={menu.entries} onClose={closeMenu} />
{/if}

<style>
  .tray {
    flex: none;
  }

  .fold {
    right: calc(13 * var(--pixel));
  }

  .page {
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
    padding: calc(3 * var(--pixel)) calc(5 * var(--pixel));
  }

  .head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(2 * var(--pixel)) calc(5 * var(--pixel));
  }

  .count {
    font-family: var(--font-detail);
  }

  .decide {
    display: inline-flex;
    gap: calc(2 * var(--pixel));
    margin-left: auto;
  }

  .row {
    display: flex;
    gap: calc(4 * var(--pixel));
    min-width: 0;
  }

  .tab-icon {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--pixel);
    flex: none;
  }

  .tab {
    width: 62px;
    height: 54px;
  }

  .caption {
    font-family: var(--font-detail);
  }

  .strip {
    flex: 1;
    min-width: 0;
    display: flex;
    gap: calc(3 * var(--pixel));
    padding: calc(3 * var(--pixel));
    overflow-x: auto;
    background: var(--shade-mid-light);
    box-shadow: var(--bevel-inset);
    scroll-snap-type: x mandatory;
  }

  .member {
    position: relative;
    flex: none;
    width: 72px;
    height: 72px;
    scroll-snap-align: start;
  }

  .picture {
    width: 100%;
    height: 100%;
    padding: 0;
    border: 0;
  }

  .member.icon .picture {
    box-shadow: inset 0 0 0 var(--pixel) var(--ink), inset 0 0 0 calc(2 * var(--pixel)) var(--attention);
  }

  .remove {
    position: absolute;
    top: var(--pixel);
    right: var(--pixel);
    display: none;
    min-height: 0;
    width: 22px;
    height: 22px;
    padding: 0;
  }

  .member:hover .remove,
  .member:focus-within .remove {
    display: grid;
    place-items: center;
  }

  .empty-strip {
    align-self: center;
    padding: 0 calc(4 * var(--pixel));
  }

  .nudge,
  .hints {
    margin: 0;
  }

  .hints {
    display: flex;
    flex-wrap: wrap;
    gap: var(--pixel) calc(7 * var(--pixel));
    font-family: var(--font-detail);
  }
</style>
