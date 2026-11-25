<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import type { ObjectDetail } from "../../lib/types";
  import Icon from "../Icon.svelte";

  interface Props {
    selection: number;
    objectKey: string;
    onClose: () => void;
  }

  let { selection, objectKey, onClose }: Props = $props();
  let detail = $state<ObjectDetail | null>(null);

  $effect(() => {
    const key = objectKey;
    void app.guard(async () => {
      detail = await api.object(selection, key);
    });
  });
</script>

<aside class="files" aria-label={text.filesPanelTitle}>
  <div class="row">
    <h2>{text.filesPanelTitle}</h2>
    <button type="button" class="button quiet close" aria-label={text.close} onclick={onClose}><Icon name="close" size={16} /></button>
  </div>
  <span class="faint">{text.filesPanelHint}</span>
  {#if detail}
    {#each detail.files as file (file.identifier)}
      <div class="file">
        <span class={file.used ? "used" : "spare"} title={file.used ? text.usedInExports : text.extraCopy}>
          <Icon name={file.used ? "check" : "dot"} />
        </span>
        <span class="path">
          <span>{file.path}</span>
          <span class="faint">{file.source === "built_in" ? text.builtIn : text.custom} · {file.file_format.toUpperCase()} · {file.used ? text.usedInExports : text.extraCopy}</span>
        </span>
      </div>
    {/each}
  {/if}
</aside>

<style>
  .files {
    flex: 0 0 320px;
    background: var(--sidebar);
    border-left: 1px solid var(--border);
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    overflow-y: auto;
  }

  .row {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  h2 {
    margin: 0;
    font-size: 17px;
  }

  .close {
    border: 0;
    padding: 8px;
  }

  .file {
    display: flex;
    gap: 10px;
    padding: 10px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    font-size: 13px;
  }

  .path {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
    overflow-wrap: anywhere;
  }

  .used {
    color: var(--keep-line);
  }

  .spare {
    color: var(--faint);
  }
</style>
