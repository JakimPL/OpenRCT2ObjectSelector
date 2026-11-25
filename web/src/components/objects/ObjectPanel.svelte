<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import type { Decision, ObjectCard, ObjectDetail } from "../../lib/types";
  import Icon from "../Icon.svelte";
  import Sprite from "../Sprite.svelte";
  import { cycle, decisionMessage, ringClass } from "./decisions";

  interface Props {
    selection: number;
    objectKey: string;
    filesOpen: boolean;
    focusedCard: boolean;
    onToggleFiles: () => void;
    onShow: (key: string) => void;
    onDecideFocused: (decision: Decision | null, allColors: boolean) => void;
    onNext: () => void;
  }

  let { selection, objectKey, filesOpen, focusedCard, onToggleFiles, onShow, onDecideFocused, onNext }: Props = $props();
  let detail = $state<ObjectDetail | null>(null);
  let rotation = $state(0);

  const MODES: { label: string; value: Decision | null }[] = [
    { label: text.followThemes, value: null },
    { label: text.keep, value: "keep" },
    { label: text.reject, value: "reject" },
    { label: text.later, value: "undecided" },
  ];

  $effect(() => {
    const key = objectKey;
    void app.revision;
    void app.guard(async () => {
      const loaded = await api.object(selection, key);
      if (loaded.key !== detail?.key) rotation = 0;
      detail = loaded;
    });
  });

  let explanation = $derived.by(() => {
    if (detail === null) return "";
    if (detail.origin === "own") return detail.own === "undecided" ? text.modeLater : text.modeOwn;
    if (detail.state === "keep") return text.modeKeptByTheme;
    if (detail.state === "reject") return text.modeRejectedByTheme;
    return text.modeUndecided(detail.themes.length);
  });

  async function setOwn(key: string, name: string, decision: Decision | null): Promise<void> {
    await app.save(async () => {
      const result = await api.decideObject(selection, key, decision, false);
      detail = key === detail?.key ? result.detail : detail;
      app.notify(decisionMessage(name, decision, 1), async () => {
        await api.restoreObjects(selection, result.previous);
      });
    });
    app.changed();
  }

  function decideFocused(decision: Decision | null, allColors: boolean): void {
    if (focusedCard) onDecideFocused(decision, allColors);
    else if (detail) void setOwn(detail.key, detail.name, decision);
  }

  function cycleColor(color: ObjectCard): void {
    void setOwn(color.key, color.name, cycle(color.own));
  }
</script>

<aside class="panel" aria-label="Focused object">
  {#if detail}
    <div class="heading-block">
      <span class="label">{detail.description}</span>
      <h2 class="heading">{detail.name}</h2>
      {#if detail.authors.length}<span class="muted">{detail.authors.join(", ")}</span>{/if}
    </div>

    <div class="actions">
      <button type="button" class="button keep" onclick={() => decideFocused("keep", false)}><kbd>K</kbd>{text.keep}</button>
      {#if detail.colors.length > 1}
        <button type="button" class="button keep" onclick={() => decideFocused("keep", true)}><kbd>A</kbd>{text.allColors}</button>
      {/if}
      <button type="button" class="button reject" onclick={() => decideFocused("reject", detail?.colors.length !== 1)}><kbd>R</kbd>{text.reject}</button>
      <button type="button" class="button quiet" onclick={() => decideFocused("undecided", detail?.colors.length !== 1)}><kbd>L</kbd>{text.later}</button>
      <button type="button" class="button quiet" onclick={() => decideFocused(null, detail?.colors.length !== 1)}><kbd>F</kbd>{text.followThemes}</button>
      <button type="button" class="button quiet" onclick={onNext}><kbd>→</kbd>{text.next}</button>
    </div>
    <span class="faint">{text.keysHint}</span>

    <section aria-label={text.decision}>
      <h3>{text.decision}</h3>
      <div class="segmented" role="radiogroup" aria-label={text.decision}>
        {#each MODES as mode (mode.label)}
          <button type="button" role="radio" aria-checked={detail.own === mode.value} onclick={() => detail && setOwn(detail.key, detail.name, mode.value)}>{mode.label}</button>
        {/each}
      </div>
      <span class="faint">{explanation}</span>
    </section>

    {#if detail.views.length}
      <section aria-label="Rotations">
        <div class="bed stage"><Sprite source={detail.views[rotation] ?? null} width={340} height={200} maximumScale={3} /></div>
        {#if detail.views.length > 1}
          <div class="rotations">
            {#each detail.views as view, index (view)}
              <button type="button" class="bed rotation" class:current={index === rotation} aria-label="Rotation {index + 1}" onclick={() => (rotation = index)}>
                <Sprite source={view} width={70} height={56} maximumScale={1} />
              </button>
            {/each}
          </div>
        {/if}
      </section>
    {/if}

    {#if detail.colors.length > 1}
      <section aria-label={text.colorVariants}>
        <h3>{text.colorVariants} <span class="faint">{detail.colors.length}</span></h3>
        <div class="colors">
          {#each detail.colors as color (color.key)}
            <button type="button" class="bed color {ringClass(color)}" title={color.name} aria-label={color.name} onclick={() => cycleColor(color)}>
              <Sprite source={color.thumbnail} width={52} height={48} maximumScale={1} />
            </button>
          {/each}
        </div>
        <span class="faint">{text.colorVariantsHint} {text.themeMembersHint}</span>
      </section>
    {/if}

    <section aria-label={text.filesTitle}>
      <div class="row">
        <h3>{text.filesTitle} <span class="faint">{detail.files.length}</span></h3>
        <button type="button" class="link" onclick={onToggleFiles}><Icon name="files" />{filesOpen ? text.filesHide : text.filesShow}</button>
      </div>
    </section>

    <section aria-label={text.themesOfObject}>
      <h3>{text.themesOfObject}</h3>
      {#if detail.themes.length}
        <ul class="themes">
          {#each detail.themes as theme (theme.key)}
            <li>
              <span>{theme.name}</span>
              <span class="faint">{theme.decision === "keep" ? text.kept : theme.decision === "reject" ? text.rejected : ""}</span>
            </li>
          {/each}
        </ul>
      {:else}
        <span class="faint">{text.noThemes}</span>
      {/if}
    </section>

    {#if detail.neighbors.length}
      <section aria-label={text.looksSimilar}>
        <h3>{text.looksSimilar}</h3>
        <div class="neighbors">
          {#each detail.neighbors as neighbor (neighbor.key)}
            <button type="button" class="neighbor" onclick={() => onShow(neighbor.key)}>
              <span class="bed neighbor-picture"><Sprite source={neighbor.thumbnail} width={90} height={52} maximumScale={1} /></span>
              <span class="neighbor-name">{neighbor.name}</span>
            </button>
          {/each}
        </div>
      </section>
    {/if}

    <section aria-label={text.checks}>
      <h3>{text.checks}</h3>
      {#each detail.issues as issue (issue.code)}
        <span class="issue"><Icon name="warning" />{issue.message}</span>
      {:else}
        <span class="ok"><Icon name="check" />{text.noProblems}</span>
      {/each}
    </section>
  {:else}
    <p class="muted">{text.loading}</p>
  {/if}
</aside>

<style>
  .heading-block {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .stage {
    height: 210px;
  }

  .rotations {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
  }

  .rotation {
    height: 60px;
    border: 2px solid transparent;
    padding: 0;
  }

  .rotation.current {
    border-color: var(--accent);
  }

  .colors {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 6px;
  }

  .color {
    height: 54px;
    padding: 2px;
    border: 2px solid var(--border);
  }

  .row {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .link {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  .themes {
    margin: 0;
    padding: 0;
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .themes li {
    display: flex;
    justify-content: space-between;
    gap: 8px;
  }

  .neighbors {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
  }

  .neighbor {
    display: flex;
    flex-direction: column;
    gap: 6px;
    align-items: stretch;
    padding: 6px;
    background: var(--raised);
    border: 1px solid var(--border);
    border-radius: 8px;
    font-size: 12px;
    color: var(--text-soft);
  }

  .neighbor-picture {
    height: 56px;
  }

  .neighbor-name {
    line-height: 1.25;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .issue,
  .ok {
    display: flex;
    gap: 8px;
    align-items: center;
    color: var(--text-soft);
  }

  .issue {
    color: var(--warning-text);
  }

  .ok {
    color: var(--keep-text);
  }
</style>
