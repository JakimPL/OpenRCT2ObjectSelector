<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import type { Decision, ThemeDecision, ThemeDetail, ThemeMember } from "../../lib/types";
  import ContextMenu from "../ContextMenu.svelte";
  import GroupBox from "../GroupBox.svelte";
  import Sprite from "../Sprite.svelte";
  import Window from "../Window.svelte";
  import { cycle, decisionMessage, reversals, ringClass, themeMessage } from "../objects/decisions";
  import { decisionEntries, menuAt, removalEntries, themeDecisionEntries, themeRemovalEntries, type OpenMenu } from "../objects/menus";

  interface Props {
    selection: number;
    themeKey: string;
    /** Whether the theme view is on screen; a hidden panel catches up when shown. */
    active: boolean;
  }

  let { selection, themeKey, active }: Props = $props();
  let detail = $state<ThemeDetail | null>(null);
  let loaded = "";
  let menu = $state<OpenMenu | null>(null);

  $effect(() => {
    const key = themeKey;
    const signature = `${selection}|${key}|${app.revision}`;
    if (!active || signature === loaded || app.removed.has(key)) return;
    loaded = signature;
    void app.guard(async () => {
      detail = await api.theme(selection, key);
    });
  });

  async function decideTheme(decision: ThemeDecision): Promise<void> {
    if (detail === null) return;
    const theme = detail.theme;
    const next = theme.decision === decision ? null : decision;
    detail = { ...detail, theme: { ...theme, decision: next } };
    await app.save(async () => {
      const result = await api.decideTheme(selection, theme.key, next);
      app.notify(themeMessage(theme.name, next), () =>
        api.restoreTheme(selection, theme.key, { restore: result.previous, expected: next }),
      );
    });
    app.changed();
  }

  async function decideMember(member: ThemeMember, next: Decision | null): Promise<void> {
    await app.save(async () => {
      const result = await api.decideObject(selection, member.key, next, false);
      if (detail !== null) {
        const changed = { ...member, own: result.detail.own, state: result.detail.state, origin: result.detail.origin };
        detail = { ...detail, members: detail.members.map((item) => (item.key === member.key ? changed : item)) };
      }
      app.notify(decisionMessage(member.name, next, 1), () =>
        api.restoreObjects(selection, reversals(result.previous, next)),
      );
    });
    app.changed();
  }

  /** A member's choices, a way to open it in the object view when that view lists its kind, and its removal. */
  function openMemberMenu(event: MouseEvent, member: ThemeMember): void {
    const entries = decisionEntries(member.own, true, (decision) => void decideMember(member, decision));
    const listing = app.summary?.listings.find((item) => item.object_type === member.object_type)?.listing;
    if (listing !== undefined) {
      entries.push(null, { label: text.showDetails, checked: null, run: () => app.reveal(member.key, listing) });
    }
    menu = menuAt(event, member.name, [...entries, ...removalEntries(member.key, member.removable, "object")]);
  }

  function openThemeMenu(event: MouseEvent): void {
    if (detail === null) return;
    const theme = detail.theme;
    const decisions = themeDecisionEntries(theme, (decision) => void decideTheme(decision));
    menu = menuAt(event, theme.name, [...decisions, ...themeRemovalEntries(theme)]);
  }

  function closeMenu(): void {
    const trigger = menu?.trigger;
    menu = null;
    trigger?.focus();
  }

</script>

<Window title={detail?.theme.name ?? text.loading} frame="grey" page="yellow" size="side">
  <div class="panel">
    {#if detail}
      {@const theme = detail.theme}
      <div class="title" role="group" aria-label={theme.name} oncontextmenu={openThemeMenu}>
        <span class="bed icon"><Sprite source={theme.icon} width={46} height={46} maximumScale={1} /></span>
        <span>{theme.source === "built_in" ? text.builtIn : text.custom} · {text.themeObjects(theme.members)}</span>
      </div>
      <div class="decide">
        <div class="buttons">
          <button type="button" class="button keep" class:on={theme.decision === "keep"} aria-pressed={theme.decision === "keep"} onclick={() => decideTheme("keep")}>{text.keepTheme}</button>
          <button type="button" class="button reject" class:on={theme.decision === "reject"} aria-pressed={theme.decision === "reject"} onclick={() => decideTheme("reject")}>{text.rejectTheme}</button>
        </div>
        <span class="faint">{text.themeNote}</span>
      </div>
      <GroupBox title={text.themeMembers}>
        <span class="faint">{text.themeSummary(theme.kept_members, theme.members, theme.own_choices)}</span>
        <div class="members">
          {#each detail.members as member (member.key)}
            <button type="button" class="member bed {ringClass(member)}" title={member.name} aria-label={member.name} aria-haspopup="menu" onclick={() => decideMember(member, cycle(member.own))} oncontextmenu={(event) => openMemberMenu(event, member)}>
              <Sprite source={member.thumbnail} width={78} height={74} maximumScale={2} />
              {#if member.own !== null}<span class="own" aria-hidden="true"></span>{/if}
              {#if member.other_kept_themes > 0}
                <span class="elsewhere" title={text.keptElsewhere(member.other_kept_themes)}>{member.other_kept_themes}</span>
              {/if}
            </button>
          {/each}
        </div>
        <div class="legend">
          <span><i class="swatch ring-theme-keep"></i>{text.keptByTheme}</span>
          <span><i class="swatch ring-own-keep"></i>{text.kept}</span>
          <span><i class="swatch ring-own-reject"></i>{text.rejected}</span>
          <span><i class="dot"></i>{text.ownChoice}</span>
          <span><i class="elsewhere sample">1</i>{text.keptElsewhereLegend}</span>
        </div>
        <span class="faint">{text.themeMembersHint}</span>
      </GroupBox>
    {:else}
      <p>{text.loading}</p>
    {/if}
  </div>
</Window>
{#if menu}
  <ContextMenu x={menu.x} y={menu.y} label={menu.label} entries={menu.entries} onClose={closeMenu} />
{/if}

<style>
  .title {
    display: flex;
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .icon {
    width: 56px;
    height: 56px;
    flex: none;
  }

  .decide {
    display: flex;
    flex-direction: column;
    gap: calc(3 * var(--pixel));
  }

  .buttons {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: calc(2 * var(--pixel));
  }

  .members {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: calc(2 * var(--pixel));
  }

  .member {
    position: relative;
    height: 84px;
    padding: 0;
    border: 0;
  }

  .own,
  .dot {
    width: calc(4 * var(--pixel));
    height: calc(4 * var(--pixel));
    background: var(--attention);
    box-shadow: 0 0 0 var(--pixel) var(--ink);
  }

  .elsewhere {
    min-width: calc(7 * var(--pixel));
    padding: 0 calc(1 * var(--pixel));
    color: var(--keep-ink);
    background: var(--keep);
    box-shadow: 0 0 0 var(--pixel) var(--ink);
    font-family: var(--font-detail);
    font-style: normal;
    line-height: 1.2;
    text-align: center;
  }

  .member .elsewhere {
    position: absolute;
    top: calc(3 * var(--pixel));
    left: calc(3 * var(--pixel));
  }

  .own {
    position: absolute;
    top: calc(3 * var(--pixel));
    right: calc(3 * var(--pixel));
  }

  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: calc(2 * var(--pixel)) calc(7 * var(--pixel));
    font-family: var(--font-detail);
  }

  .legend span {
    display: inline-flex;
    align-items: center;
    gap: calc(3 * var(--pixel));
  }

  .swatch {
    width: calc(10 * var(--pixel));
    height: calc(8 * var(--pixel));
    background: var(--shade-bed);
  }
</style>
