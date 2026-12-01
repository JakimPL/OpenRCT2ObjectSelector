<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { partNames, text, typeNames } from "../../lib/messages";
  import { tray } from "../../lib/theme-tray.svelte";
  import type { Scheme } from "../../lib/schemes";
  import type { Decision, ObjectCard, ObjectDetail } from "../../lib/types";
  import GroupBox from "../GroupBox.svelte";
  import Icon from "../Icon.svelte";
  import Sprite from "../Sprite.svelte";
  import Window from "../Window.svelte";
  import ContextMenu from "../ContextMenu.svelte";
  import { cycle, decisionMessage, reversals, ringClass } from "./decisions";
  import { OBJECT_CHOICES, PLAIN_CHOICES, decisionEntries, menuAt, removalEntries, type OpenMenu } from "./menus";

  interface Props {
    selection: number;
    objectKey: string;
    /** Whether the view holding this panel is on screen; a hidden panel catches up when shown. */
    active: boolean;
    frame: Scheme;
    filesOpen: boolean;
    focusedCard: boolean;
    onToggleFiles: () => void;
    onShow: (key: string) => void;
    onDecideFocused: (decision: Decision | null, allColors: boolean) => void;
    /** Adds the outlined card to the theme being built, or takes it out, as T does. */
    onPickFocused: () => void;
    onNext: () => void;
  }

  let { selection, objectKey, active, frame, filesOpen, focusedCard, onToggleFiles, onShow, onDecideFocused, onPickFocused, onNext }: Props = $props();
  let detail = $state<ObjectDetail | null>(null);
  let loaded = "";
  let menu = $state<OpenMenu | null>(null);
  let rotation = $state(0);

  $effect(() => {
    const key = objectKey;
    const signature = `${selection}|${key}|${app.revision}`;
    if (!active || signature === loaded || app.removed.has(key)) return;
    loaded = signature;
    void app.guard(async () => {
      const fetched = await api.object(selection, key);
      if (fetched.key !== detail?.key) rotation = 0;
      detail = fetched;
    });
  });

  let explanation = $derived.by(() => {
    if (detail === null) return "";
    if (!detail.themeable) return text.modeNoThemes;
    if (detail.origin === "own") return detail.own === "undecided" ? text.modeLater : text.modeOwn;
    if (detail.state === "keep") return text.modeKeptByTheme;
    if (detail.state === "reject") return text.modeRejectedByTheme;
    return text.modeUndecided(detail.themes.length);
  });

  /** The shown object's own choices and its removal, from a right click on its description or picture. */
  function openMenu(event: MouseEvent): void {
    if (detail === null) return;
    const shown = detail;
    const decisions = decisionEntries(shown.own, shown.themeable, (decision) => void setOwn(shown.key, shown.name, decision));
    menu = menuAt(event, shown.name, [...decisions, ...removalEntries(shown.key, shown.removable, "object")]);
  }

  function closeMenu(): void {
    const trigger = menu?.trigger;
    menu = null;
    trigger?.focus();
  }

  async function setOwn(key: string, name: string, decision: Decision | null): Promise<void> {
    await app.save(async () => {
      const result = await api.decideObject(selection, key, decision, false);
      detail = key === detail?.key ? result.detail : detail;
      app.notify(decisionMessage(name, decision, 1), () =>
        api.restoreObjects(selection, reversals(result.previous, decision)),
      );
    });
    app.changed();
  }

  function decideFocused(decision: Decision | null, allColors: boolean): void {
    if (focusedCard) onDecideFocused(decision, allColors);
    else if (detail) void setOwn(detail.key, detail.name, decision);
  }

  function pickFocused(): void {
    if (focusedCard) {
      onPickFocused();
      return;
    }
    const theme = tray.theme;
    if (detail === null || theme === null) return;
    const pick = { key: detail.key, name: detail.name, allColors: false };
    void (tray.members.has(detail.key) ? tray.removeMembers(theme.key, [pick]) : tray.addMembers(theme.key, [pick]));
  }

  function cycleColor(color: ObjectCard): void {
    void setOwn(color.key, color.name, cycle(color.own));
  }
</script>

<Window title={detail?.name ?? text.loading} {frame} page="yellow" size="side">
  <div class="panel">
    {#if detail}
      <div class="heading-block" role="group" aria-label={detail.name} oncontextmenu={openMenu}>
        <span>{detail.description}</span>
        {#if detail.authors.length}<span class="reading">{detail.authors.join(", ")}</span>{/if}
      </div>

      <div class="actions">
        <button type="button" class="button keep" onclick={() => decideFocused("keep", false)}>{text.keep}<kbd>K</kbd></button>
        {#if detail.colors.length > 1}
          <button type="button" class="button keep" onclick={() => decideFocused("keep", true)}>{text.allColors}<kbd>A</kbd></button>
        {/if}
        <button type="button" class="button reject" onclick={() => decideFocused("reject", detail?.colors.length !== 1)}>{text.reject}<kbd>R</kbd></button>
        <button type="button" class="button" onclick={() => decideFocused("undecided", detail?.colors.length !== 1)}>{text.later}<kbd>L</kbd></button>
        <button type="button" class="button" onclick={() => decideFocused(null, detail?.colors.length !== 1)}>
          {detail.themeable ? text.followThemes : text.clearChoice}<kbd>F</kbd>
        </button>
        <button type="button" class="button" onclick={onNext}>{text.next}<kbd>▶</kbd></button>
      </div>
      {#if tray.theme !== null && detail.themeable}
        <button type="button" class="button theme-pick" onclick={pickFocused}>
          <span><span class="badge yours">{text.yours}</span> {tray.members.has(detail.key) ? text.removeFrom(tray.theme.name) : text.addTo(tray.theme.name)}</span><kbd>T</kbd>
        </button>
      {/if}
      <span class="faint">{detail.themeable ? text.keysHint : text.keysHintPlain}</span>

      <GroupBox title={text.decision}>
        <div class="segmented" role="radiogroup" aria-label={text.decision}>
          {#each detail.themeable ? OBJECT_CHOICES : PLAIN_CHOICES as mode (mode.label)}
            <button type="button" role="radio" aria-checked={detail.own === mode.value} onclick={() => detail && setOwn(detail.key, detail.name, mode.value)}>{mode.label}</button>
          {/each}
        </div>
        <span class="faint">{explanation}</span>
      </GroupBox>

      {#if detail.views.length}
        <section aria-label={text.views}>
          <div class="bed stage" role="group" aria-label={text.views} oncontextmenu={openMenu}><Sprite source={detail.views[rotation]?.url ?? null} width={380} height={236} maximumScale={3} /></div>
          {#if detail.views.length > 1}
            <div class="rotations">
              {#each detail.views as view, index (view.url)}
                <button type="button" class="bed rotation" class:current={index === rotation} aria-label={text.viewLabel(view.role, view.number)} title={text.viewLabel(view.role, view.number)} onclick={() => (rotation = index)}>
                  <Sprite source={view.url} width={84} height={72} maximumScale={1} />
                </button>
              {/each}
            </div>
          {/if}
        </section>
      {/if}

      {#if detail.colors.length > 1}
        <GroupBox title={text.counted(text.colorVariants, detail.colors.length)}>
          <div class="colors">
            {#each detail.colors as color (color.key)}
              <button type="button" class="bed color {ringClass(color)}" title={color.name} aria-label={color.name} onclick={() => cycleColor(color)}>
                <Sprite source={color.thumbnail} width={52} height={48} maximumScale={1} />
              </button>
            {/each}
          </div>
          <span class="faint">{text.colorVariantsHint} {text.themeMembersHint}</span>
        </GroupBox>
      {/if}

      <div class="row">
        <span>{text.counted(text.filesTitle, detail.files.length)}</span>
        <button type="button" class="button" class:on={filesOpen} onclick={onToggleFiles}><Icon name="files" />{filesOpen ? text.filesHide : text.filesShow}</button>
      </div>

      {#if detail.themeable}
      <GroupBox title={text.themesOfObject}>
        {#if detail.themes.length}
          <ul class="themes">
            {#each detail.themes as theme (theme.key)}
              <li>
                <span>{theme.name}</span>
                {#if theme.decision}<span class="badge theme">{theme.decision === "keep" ? text.kept : text.rejected}</span>{/if}
              </li>
            {/each}
          </ul>
        {:else}
          <span class="faint">{text.noThemes}</span>
        {/if}
      </GroupBox>
      {/if}

      {#each detail.same_look as match (match.kind)}
        <GroupBox title={text.counted(partNames[match.kind], match.total)}>
          <div class="neighbors">
            {#each match.objects as twin (twin.key)}
              <button type="button" class="neighbor" onclick={() => onShow(twin.key)}>
                <span class="bed neighbor-picture"><Sprite source={twin.thumbnail} width={100} height={60} maximumScale={1} /></span>
                <span class="neighbor-name">{twin.name}</span>
                <span class="faint">{typeNames[twin.object_type]}</span>
              </button>
            {/each}
          </div>
        </GroupBox>
      {/each}

      {#if detail.neighbors.length}
        <GroupBox title={text.looksSimilar}>
          <div class="neighbors">
            {#each detail.neighbors as neighbor (neighbor.key)}
              <button type="button" class="neighbor" onclick={() => onShow(neighbor.key)}>
                <span class="bed neighbor-picture"><Sprite source={neighbor.thumbnail} width={100} height={60} maximumScale={1} /></span>
                <span class="neighbor-name">{neighbor.name}</span>
              </button>
            {/each}
          </div>
        </GroupBox>
      {/if}

      <GroupBox title={text.checks}>
        {#each detail.issues as issue (issue.code)}
          <span class="issue"><Icon name="warning" /><span class="reading">{issue.message}</span></span>
        {:else}
          <span class="ok"><Icon name="check" />{text.noProblems}</span>
        {/each}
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
  .heading-block {
    display: flex;
    flex-direction: column;
  }

  .actions {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: calc(2 * var(--pixel));
  }

  .actions .button {
    justify-content: space-between;
    padding-inline: calc(4 * var(--pixel));
  }

  .theme-pick {
    justify-content: space-between;
    padding-inline: calc(4 * var(--pixel));
  }

  section {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }

  .stage {
    height: 250px;
  }

  .rotations {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: calc(2 * var(--pixel));
  }

  .rotation {
    height: 84px;
    border: 0;
    padding: 0;
  }

  .rotation.current {
    box-shadow: inset 0 0 0 var(--pixel) var(--attention);
  }

  .colors {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: calc(2 * var(--pixel));
  }

  .color {
    height: 56px;
    padding: 0;
    border: 0;
  }

  .row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: calc(4 * var(--pixel));
  }

  .themes {
    margin: 0;
    padding: 0;
    list-style: none;
    display: flex;
    flex-direction: column;
  }

  .themes li {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .neighbors {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: calc(2 * var(--pixel));
  }

  .neighbor {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
    align-items: stretch;
    padding: calc(3 * var(--pixel));
    border: 0;
    color: var(--ink);
    font-family: var(--font-detail);
    background: var(--shade-light);
    box-shadow: var(--bevel-raised);
  }

  .neighbor:hover {
    background: var(--shade-lighter);
  }

  .neighbor-picture {
    height: 64px;
  }

  .neighbor-name {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .issue,
  .ok {
    display: flex;
    gap: calc(4 * var(--pixel));
    align-items: center;
  }

  .issue {
    color: var(--reject);
  }

  .ok {
    color: var(--keep-ink);
  }
</style>
