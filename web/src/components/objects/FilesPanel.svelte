<script lang="ts">
  import { api } from "../../lib/api";
  import { app } from "../../lib/app.svelte";
  import { text } from "../../lib/messages";
  import type { ObjectDetail } from "../../lib/types";
  import Icon from "../Icon.svelte";
  import Window from "../Window.svelte";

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

<Window title={text.filesPanelTitle} frame="grey" page="yellow" size="narrow" {onClose}>
  <div class="panel">
    <span class="faint">{text.filesPanelHint}</span>
    {#if detail}
      {#each detail.files as file (file.identifier)}
        <div class="file">
          <span class={file.used ? "used" : "spare"} title={file.used ? text.usedInExports : text.extraCopy}>
            <Icon name={file.used ? "check" : "dot"} />
          </span>
          <span class="path reading">
            <span>{file.path}</span>
            <span>{file.source === "built_in" ? text.builtIn : text.custom} · {file.file_format.toUpperCase()} · {file.used ? text.usedInExports : text.extraCopy}</span>
          </span>
        </div>
      {/each}
    {/if}
  </div>
</Window>

<style>
  .file {
    display: flex;
    gap: calc(4 * var(--pixel));
    padding: calc(4 * var(--pixel));
    background: var(--shade-mid-light);
    box-shadow: var(--bevel-inset);
  }

  .path {
    display: flex;
    flex-direction: column;
    gap: var(--pixel);
    min-width: 0;
    overflow-wrap: anywhere;
  }

  .used {
    color: var(--keep-ink);
  }

  .spare {
    color: var(--shade-dark);
  }
</style>
