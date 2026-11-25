<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import type { ThemeDecision, ObjectCard, ThemeDetail } from "../../lib/types";
  import Sprite from "../Sprite.svelte";
  import { cycle, decisionMessage, ringClass, themeMessage } from "../objects/decisions";

  interface Props {
    selection: number;
    themeKey: string;
  }

  let { selection, themeKey }: Props = $props();
  let detail = $state<ThemeDetail | null>(null);

  $effect(() => {
    const key = themeKey;
    void app.revision;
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
      app.notify(themeMessage(theme.name, next), async () => {
        await api.decideTheme(selection, theme.key, result.previous);
      });
    });
    app.changed();
  }

  async function cycleMember(member: ObjectCard): Promise<void> {
    const next = cycle(member.own);
    await app.save(async () => {
      const result = await api.decideObject(selection, member.key, next, false);
      if (detail !== null) {
        const changed = { ...member, own: result.detail.own, state: result.detail.state, origin: result.detail.origin };
        detail = { ...detail, members: detail.members.map((item) => (item.key === member.key ? changed : item)) };
      }
      app.notify(decisionMessage(member.name, next, 1), async () => {
        await api.restoreObjects(selection, result.previous);
      });
    });
    app.changed();
  }
</script>

<aside class="panel" aria-label="Open theme">
  {#if detail}
    {@const theme = detail.theme}
    <div class="title">
      <span class="icon"><Sprite source={theme.icon} width={46} height={46} maximumScale={1} /></span>
      <div>
        <h2 class="heading">{theme.name}</h2>
        <span class="muted">{theme.source === "built_in" ? text.builtIn : text.custom} · {text.themeObjects(theme.members)}</span>
      </div>
    </div>
    <div class="decide">
      <div class="buttons">
        <button type="button" class="button keep" class:on={theme.decision === "keep"} aria-pressed={theme.decision === "keep"} onclick={() => decideTheme("keep")}>{text.keepTheme}</button>
        <button type="button" class="button reject" class:on={theme.decision === "reject"} aria-pressed={theme.decision === "reject"} onclick={() => decideTheme("reject")}>{text.rejectTheme}</button>
      </div>
      <span class="faint">{text.themeNote}</span>
    </div>
    <section aria-label={text.themeMembers}>
      <div>
        <h3>{text.themeMembers}</h3>
        <span class="faint">{text.themeSummary(theme.kept_members, theme.members, theme.own_choices)}</span>
      </div>
      <div class="members">
        {#each detail.members as member (member.key)}
          <button type="button" class="member bed {ringClass(member)}" title={member.name} aria-label={member.name} onclick={() => cycleMember(member)}>
            <Sprite source={member.thumbnail} width={78} height={74} maximumScale={2} />
            {#if member.own !== null}<span class="own" aria-hidden="true"></span>{/if}
          </button>
        {/each}
      </div>
      <div class="legend faint">
        <span><i class="swatch ring-theme-keep"></i>{text.keptByTheme}</span>
        <span><i class="swatch ring-own-keep"></i>{text.kept}</span>
        <span><i class="swatch ring-own-reject"></i>{text.rejected}</span>
        <span><i class="dot"></i>{text.ownChoice}</span>
      </div>
      <span class="faint">{text.themeMembersHint}</span>
    </section>
  {:else}
    <p class="muted">{text.loading}</p>
  {/if}
</aside>

<style>
  .title {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .icon {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 52px;
    height: 52px;
    flex: none;
    background: var(--raised);
    border-radius: 10px;
  }

  .decide {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .buttons {
    display: flex;
    gap: 8px;
  }

  .buttons .button {
    flex: 1;
  }

  .members {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
  }

  .member {
    position: relative;
    height: 82px;
    padding: 2px;
    border: 2px solid var(--border);
  }

  .own {
    position: absolute;
    top: 4px;
    right: 4px;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 0 2px var(--background);
  }

  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 14px;
    font-size: 12px;
  }

  .legend span {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  .swatch {
    width: 14px;
    height: 10px;
    border-radius: 3px;
  }

  .dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--accent);
  }

</style>
